"""Dependency-free application service for browser-assisted job captures."""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, cast

from pydantic import BaseModel, ValidationError

from modules.ai.deadline import ai_deadline
from modules.ai.structured_analysis import analyze_structured, get_provider
from modules.context import (
    CareerContextEngine,
    CareerContextPurpose,
    context_brief,
    context_to_memory_evidence,
)
from modules.core.opportunity_identity import (
    opportunity_identity_hash,
    same_opportunity,
    source_domain,
)
from modules.core.text_utils import counted
from modules.github_analyzer import analyze_github_repository, project_report_from_github_analysis
from modules.github_analyzer.exceptions import GitHubAnalyzerError
from modules.local_api.compatibility import (
    APP_VERSION,
    ENABLED_EXTENSION_FLOWS,
    compatible_extension,
)
from modules.local_api.origins import companion_origin_allowed
from modules.local_api.schemas import (
    ApplicationBatchPayload,
    BrowserCapturePayload,
    CaptureActionRequest,
    CompanionAnalysisContext,
    CompanionCaptureRecord,
    CompanionContextSummaryResponse,
    CompanionFeedbackRequest,
    CompanionFeedbackResponse,
    CompanionHandshakeRequest,
    CompanionHandshakeResponse,
    CompanionRepositoryRequest,
    CompanionRepositoryResponse,
    CompanionResponse,
    ProjectCompanionResponse,
    utc_now,
)
from modules.local_api.security import (
    configured_token,
    is_local_client,
    sanitize_text,
)
from modules.memory import CareerMemory
from modules.memory.memory_filters import proves_the_person
from modules.opportunities import OpportunityStore
from modules.parsers.job_description_parser import parse_job_description
from modules.portfolio import (
    ProjectAnalysisPayload,
    ProjectAnalysisRecord,
    ProjectAnalysisReport,
    ProjectAnalysisStore,
    analyze_project,
)
from modules.schemas.job_analysis import JobAnalysisSchema, Recommendation
from modules.schemas.user_preferences import UserPreferences
from modules.scraping.connectors.manual_url import opportunity_from_text
from modules.security import LocalAuthManager, PairingError, RequestLimitError, RequestPolicy
from modules.storage import (
    AnalysisSnapshot,
    JobSnapshot,
    PublicExamSnapshot,
    ResumeSnapshot,
    SnapshotStore,
)
from modules.storage.backup import recover_interrupted_restore
from modules.storage.json_recovery import (
    JsonStoreError,
    atomic_write_json,
    atomic_write_jsonl,
    load_jsonl,
    serialized_write,
)
from modules.tracker.job_tracker import JobTracker


def sanitize_capture(payload: BrowserCapturePayload) -> BrowserCapturePayload:
    """Sanitize only user-visible text while preserving typed metadata."""
    return payload.model_copy(
        update={
            "page_title": sanitize_text(payload.page_title, limit=500),
            "domain": sanitize_text(payload.domain, limit=255),
            "visible_text": sanitize_text(payload.visible_text, limit=200_000),
            "job_title": sanitize_text(payload.job_title, limit=500),
            "company": sanitize_text(payload.company, limit=500),
            "location": sanitize_text(payload.location, limit=500),
            "description": sanitize_text(payload.description, limit=100_000),
            "extraction_strategy": sanitize_text(payload.extraction_strategy, limit=80),
            "structured_data": _safe_structured_data(payload.structured_data),
        }
    )


def _safe_structured_data(payload: dict[str, object]) -> dict[str, object]:
    """Keep only bounded public JobPosting fields from page JSON-LD."""
    allowed = {
        "@context",
        "@type",
        "title",
        "description",
        "datePosted",
        "validThrough",
        "employmentType",
        "hiringOrganization",
        "jobLocation",
        "jobLocationType",
        "applicantLocationRequirements",
        "baseSalary",
        "identifier",
        "url",
    }
    result: dict[str, object] = {}
    for key, value in payload.items():
        if key not in allowed:
            continue
        if isinstance(value, str):
            result[key] = sanitize_text(value, limit=20_000)
        elif isinstance(value, (bool, int, float)) or value is None:
            result[key] = value
        elif isinstance(value, (dict, list)):
            encoded = json.dumps(value, ensure_ascii=False, default=str)
            if len(encoded) <= 30_000:
                result[key] = value
    return result


class CompanionCaptureStore:
    """Small atomic JSONL store for browser captures."""

    def __init__(self, path: str | Path | None = None) -> None:
        base = Path(os.getenv("SOTUHIRE_DATA_DIR", "data"))
        self.path = Path(path) if path is not None else base / "companion" / "captures.jsonl"

    def list(self) -> list[CompanionCaptureRecord]:
        records = load_jsonl(
            self.path,
            validator=CompanionCaptureRecord.model_validate,
        )
        return sorted(records, key=lambda record: record.updated_at, reverse=True)

    def get(self, capture_id: str) -> CompanionCaptureRecord | None:
        return next((record for record in self.list() if record.id == capture_id), None)

    @serialized_write
    def save(self, record: CompanionCaptureRecord) -> CompanionCaptureRecord:
        records = self.list()
        record = record.model_copy(update={"updated_at": utc_now()})
        for index, current in enumerate(records):
            if current.id == record.id:
                records[index] = record
                break
        else:
            records.append(record)
        self._write(records)
        return record

    def clear(self) -> None:
        self.path.unlink(missing_ok=True)

    def _write(self, records: list[CompanionCaptureRecord]) -> None:
        atomic_write_jsonl(
            self.path,
            [record.model_dump(mode="json") for record in records],
        )


class CompanionUnavailableError(Exception):
    """The analysis could not be made now; the caller keeps its own local result."""


class AppBridge(Protocol):
    """What only the web app's services know: the AI provider, permissions and traces saved there.

    The extension is paired with the Companion, not with the web app's API, so these calls reach
    those services through here. apps/api/services/companion.py implements it.
    """

    def analyze_repository(self, request: CompanionRepositoryRequest) -> dict[str, object]: ...

    def refine_project(
        self, payload: ProjectAnalysisPayload, report: ProjectAnalysisReport
    ) -> ProjectAnalysisReport: ...

    def save_feedback(self, request: CompanionFeedbackRequest) -> str: ...


class LocalCompanionService:
    """Capture, analyze, and track browser-assisted opportunities locally."""

    def __init__(
        self,
        *,
        capture_store: CompanionCaptureStore | None = None,
        opportunity_store: OpportunityStore | None = None,
        memory: CareerMemory | None = None,
        tracker: JobTracker | None = None,
        context_path: str | Path | None = None,
        project_store: ProjectAnalysisStore | None = None,
        app_bridge: AppBridge | None = None,
    ) -> None:
        self.app_bridge = app_bridge
        base = Path(os.getenv("SOTUHIRE_DATA_DIR", "data"))
        self.capture_store = capture_store or CompanionCaptureStore()
        self.opportunity_store = opportunity_store or OpportunityStore(
            base / "sotuhire-opportunities.json"
        )
        self.memory = memory or CareerMemory()
        self.tracker = tracker or JobTracker(base)
        self.context_path = (
            Path(context_path)
            if context_path is not None
            else base / "companion" / "active-context.json"
        )
        self.project_store = project_store or ProjectAnalysisStore(
            base / "portfolio" / "project-analyses.jsonl"
        )
        self.snapshots = SnapshotStore(base / "sotuhire.db")

    def health(self) -> CompanionResponse:
        return CompanionResponse(message="SotuHire Local Companion disponível.")

    def handshake(self, request: CompanionHandshakeRequest) -> CompanionHandshakeResponse:
        """Negotiate extension/companion capabilities without exchanging secrets."""
        compatible, warnings = compatible_extension(request.extension_version)
        return CompanionHandshakeResponse(
            extension_version=request.extension_version,
            compatible=compatible,
            warnings=warnings,
        )

    def context_summary(self) -> CompanionContextSummaryResponse:
        """Return a short, non-sensitive context summary for the extension popup."""
        context = self._load_context()
        career_context = CareerContextEngine().build(
            CareerContextPurpose.EXTENSION,
            query="extensão local companion",
            max_evidence=8,
        )
        records = self.capture_store.list()
        provider = (context.provider or "local").strip().lower()
        public_exam_count = sum(1 for record in records if record.capture.kind == "public_exam")
        safe_summary = context_brief(career_context)
        profile_available = bool(context.resume_text.strip() or safe_summary)
        return CompanionContextSummaryResponse(
            app_version=os.getenv("SOTUHIRE_APP_VERSION", APP_VERSION),
            profile_available=profile_available,
            profile_summary=(
                safe_summary or "Resumo seguro disponível no backend local."
                if profile_available
                else "Perfil local ainda sem resumo seguro ativo."
            ),
            enabled_flows=list(ENABLED_EXTENSION_FLOWS),
            ai_provider_status="configured" if provider not in {"", "local"} else "local",
            warnings=(
                [
                    *career_context.warnings,
                    counted(
                        f"{public_exam_count} [captura de edital/concurso aguarda|capturas de edital/concurso aguardam] revisão."
                    ),
                ]
                if public_exam_count
                else career_context.warnings
            ),
        )

    def save_active_context(self, context: CompanionAnalysisContext) -> Path:
        return atomic_write_json(self.context_path, context.model_dump(mode="json"))

    def capture_job(self, payload: BrowserCapturePayload) -> CompanionResponse:
        clean = sanitize_capture(payload)
        capture_id = opportunity_identity_hash(
            clean.job_title or clean.page_title,
            clean.company,
            clean.url,
        )
        records = self.capture_store.list()
        current = next(
            (
                record
                for record in records
                if same_opportunity(
                    left_title=record.capture.job_title or record.capture.page_title,
                    left_company=record.capture.company,
                    left_urls=record.source_urls or [record.capture.url],
                    right_title=clean.job_title or clean.page_title,
                    right_company=clean.company,
                    right_url=clean.url,
                )
            ),
            None,
        )
        if current is not None:
            capture_id = current.id
        elif any(record.id == capture_id for record in records):
            # Several vacancies read from one list page share its address.
            capture_id = opportunity_identity_hash(
                f"{clean.job_title or clean.page_title} {clean.url}", clean.company
            )
        text = clean.description or clean.visible_text
        snapshot = self.snapshots.create_job(
            JobSnapshot(
                opportunity_id=capture_id,
                title=clean.job_title or clean.page_title,
                organization=clean.company,
                location=clean.location,
                description=text,
                source_url=clean.url,
                source_refs=list(
                    dict.fromkeys([*(current.source_urls if current else []), clean.url])
                ),
                source_kind=clean.collection_method,
                raw_text=text,
                # captured_at is when, not what: kept out of the content the hash compares, or
                # re-capturing an unchanged page reported "A vaga mudou" and marked the analyses,
                # variant and kit built on it stale
                structured_data=clean.model_dump(mode="json", exclude={"captured_at"}),
                captured_at=clean.captured_at,
            )
        )
        previous_artifacts_stale = bool(
            current and current.content_hash and current.content_hash != snapshot.content_hash
        )
        record = self.capture_store.save(
            (
                current
                or CompanionCaptureRecord(
                    id=capture_id,
                    capture=clean,
                    source_urls=[clean.url],
                    source_domains=[source_domain(clean.url)],
                )
            ).model_copy(
                update={
                    "capture": clean,
                    "source_urls": list(
                        dict.fromkeys([*(current.source_urls if current else []), clean.url])
                    ),
                    "source_domains": list(
                        dict.fromkeys(
                            [
                                *(current.source_domains if current else []),
                                source_domain(clean.url),
                            ]
                        )
                    ),
                    "snapshot_id": snapshot.snapshot_id,
                    "snapshot_history": list(
                        dict.fromkeys(
                            [*(current.snapshot_history if current else []), snapshot.snapshot_id]
                        )
                    ),
                    "content_hash": snapshot.content_hash,
                }
            )
        )
        opportunity = opportunity_from_text(
            text,
            source="Extensão assistiva SotuHire",
            source_url=clean.url,
            collection_method="browser_assisted_capture",
        ).model_copy(
            update={
                "title": clean.job_title or clean.page_title,
                "company": clean.company or None,
                "location": clean.location or None,
                "confidence": 0.8,
            }
        )
        self.opportunity_store.save_many([opportunity])
        self.memory.remember_opportunity(
            title=clean.job_title or clean.page_title,
            company=clean.company,
            source="browser_assisted_capture",
            source_id=record.id,
            details=text,
            tags=["browser_assisted_capture", clean.domain],
        )
        return CompanionResponse(
            message="Vaga salva no SotuHire.",
            capture_id=record.id,
            snapshot_id=snapshot.snapshot_id,
            artifact_status="stale" if previous_artifacts_stale else "current",
            stale_reason=(
                "A vaga mudou; análises, variante e kit anteriores devem ser recalculados."
                if previous_artifacts_stale
                else ""
            ),
        )

    def capture_public_exam(self, payload: BrowserCapturePayload) -> CompanionResponse:
        """Save a visible edital/concurso page without treating it as a private job."""
        clean = sanitize_capture(payload).model_copy(update={"kind": "public_exam"})
        capture_id = opportunity_identity_hash(
            clean.page_title or "edital-concurso",
            "public_exam",
            clean.url,
        )
        current = next(
            (
                record
                for record in self.capture_store.list()
                if record.capture.kind == "public_exam" and clean.url in record.source_urls
            ),
            None,
        )
        if current is not None:
            capture_id = current.id
        text = clean.description or clean.visible_text
        snapshot = self.snapshots.create_public_exam(
            PublicExamSnapshot(
                notice_id=capture_id,
                raw_text=text,
                structured_notice=clean.model_dump(mode="json", exclude={"captured_at"}),
                captured_at=clean.captured_at,
            )
        )
        record = self.capture_store.save(
            (
                current
                or CompanionCaptureRecord(
                    id=capture_id,
                    capture=clean,
                    source_urls=[clean.url],
                    source_domains=[source_domain(clean.url)],
                )
            ).model_copy(
                update={
                    "capture": clean,
                    "source_urls": list(
                        dict.fromkeys([*(current.source_urls if current else []), clean.url])
                    ),
                    "source_domains": list(
                        dict.fromkeys(
                            [
                                *(current.source_domains if current else []),
                                source_domain(clean.url),
                            ]
                        )
                    ),
                    "snapshot_id": snapshot.snapshot_id,
                    "snapshot_history": list(
                        dict.fromkeys(
                            [*(current.snapshot_history if current else []), snapshot.snapshot_id]
                        )
                    ),
                    "content_hash": snapshot.content_hash,
                }
            )
        )
        return CompanionResponse(
            message="Edital salvo para você revisar.",
            capture_id=record.id,
            snapshot_id=snapshot.snapshot_id,
        )

    def analyze_capture(self, request: CaptureActionRequest) -> CompanionResponse:
        record = self._resolve_record(request)
        context = self._load_context()
        career_context = CareerContextEngine().build(
            CareerContextPurpose.EXTENSION,
            query=record.capture.description or record.capture.visible_text,
            max_evidence=40,
        )
        # Facts only: a goal or a restriction names technologies without proving them.
        confirmed_facts = "\n".join(
            f"- {item.title}: {item.excerpt}"
            for item in context_to_memory_evidence(career_context, max_items=40)
            if item.confirmed_by_user
        )
        resume_text = context.resume_text or confirmed_facts
        job_text = record.capture.description or record.capture.visible_text
        evidence = [
            item
            for item in self.memory.retriever.retrieve(job_text, top_k=6)
            if proves_the_person(item)
        ]
        if not resume_text.strip() and not evidence:
            # Nothing about the person yet: a score would only describe the vacancy.
            return CompanionResponse(
                message="Vaga salva. Preencha o seu Perfil no SotuHire para comparar.",
                capture_id=record.id,
                snapshot_id=record.snapshot_id,
            )
        result = analyze_structured(
            resume_text,
            job_text,
            UserPreferences.model_validate(context.preferences),
            # By rules, always: the AI choices saved in Settings are applied by the app itself, and
            # the provider named in an old context file is not the person's current permission.
            provider=get_provider("local"),
            memory_evidence=evidence,
        )
        job = parse_job_description(job_text)
        self.memory.remember_analysis(
            result.analysis,
            job_title=record.capture.job_title or job.title,
            company=record.capture.company or job.company,
            source_id=record.id,
        )
        summary = {
            "match_score": result.analysis.match_score,
            "ats_score": result.analysis.ats_score,
            "recommendation": result.analysis.recommendation,
            "provider": result.provider,
            "fallback_used": result.fallback_used,
        }
        resume_snapshot_id = ""
        if resume_text.strip():
            resume_snapshot_id = self.snapshots.create_resume(
                ResumeSnapshot(
                    profile_id="default",
                    resume_variant_id="extension-context",
                    title="Contexto usado pela extensão",
                    content=resume_text,
                )
            ).snapshot_id
        analysis_snapshot = self.snapshots.create_analysis(
            AnalysisSnapshot(
                analysis_type="extension_match",
                job_snapshot_id=record.snapshot_id,
                resume_snapshot_id=resume_snapshot_id,
                provider_requested="local",
                provider_used=result.provider,
                model_requested=getattr(result, "model", "local"),
                model_used=getattr(result, "model", "local"),
                prompt_id="match_engine_v2_local",
                prompt_version="1.0.0",
                fallback_used=result.fallback_used,
                result=result.analysis.model_dump(mode="json"),
                evidence_used=[item.model_dump(mode="json") for item in evidence],
                source_refs=record.source_urls,
            )
        )
        self.capture_store.save(
            record.model_copy(
                update={
                    "status": "analyzed",
                    "analysis_summary": summary,
                    "analysis_snapshot_id": analysis_snapshot.snapshot_id,
                }
            )
        )
        return CompanionResponse(
            message="Vaga comparada com o seu Perfil.",
            capture_id=record.id,
            match_score=result.analysis.match_score,
            ats_score=result.analysis.ats_score,
            recommendation=result.analysis.recommendation,
            provider=result.provider,
            snapshot_id=record.snapshot_id,
        )

    def track_capture(self, request: CaptureActionRequest) -> CompanionResponse:
        analysis_response = self.analyze_capture(request)
        record = self.capture_store.get(analysis_response.capture_id)
        if record is None:
            raise KeyError("Captura não encontrada após análise.")
        summary = record.analysis_summary
        analysis = JobAnalysisSchema(
            match_score=_summary_int(summary, "match_score"),
            ats_score=_summary_int(summary, "ats_score"),
            opportunity_fit_score=0,
            risk_score=0,
            recommendation=cast(
                Recommendation, str(summary.get("recommendation", "save_for_later"))
            ),
        )
        tracked = self.tracker.add_analysis(
            analysis,
            job_title=record.capture.job_title or record.capture.page_title,
            company=record.capture.company,
            privacy_acknowledged=True,
            source_url=record.capture.url,
            collection_method=record.capture.collection_method,
            requirements=parse_job_description(
                record.capture.description or record.capture.visible_text
            ).required_skills,
            job_text=record.capture.description or record.capture.visible_text,
            resume_text=self._load_context().resume_text,
            source_capture_id=record.id,
            existing_job_snapshot_id=record.snapshot_id,
            trace={
                "provider_requested": str(summary.get("provider", "local")),
                "provider_used": str(summary.get("provider", "local")),
                "fallback_used": bool(summary.get("fallback_used", False)),
            },
        )
        self.capture_store.save(
            record.model_copy(update={"status": "tracked", "tracker_id": tracked.id})
        )
        return CompanionResponse(
            message="Vaga no Tracker.",
            capture_id=record.id,
            match_score=analysis_response.match_score,
            ats_score=analysis_response.ats_score,
            recommendation=analysis.recommendation,
            provider=str(summary.get("provider", "local")),
            tracker_id=tracked.id,
            snapshot_id=record.snapshot_id,
        )

    def import_applications(self, payload: ApplicationBatchPayload) -> CompanionResponse:
        """Import jobs already applied to from a manually opened tracker page."""
        tracker_ids: list[str] = []
        known_ids = {record.id for record in self.tracker.list_analyses()}
        new_count = 0
        for capture in payload.applications:
            clean = sanitize_capture(capture)
            response = self.capture_job(clean)
            parsed = parse_job_description(clean.description or clean.visible_text)
            saved = self.tracker.add_existing_application(
                job_title=clean.job_title or clean.page_title,
                company=clean.company,
                source_url=clean.url,
                notes="Importada de uma lista de candidaturas pela extensão assistiva.",
                collection_method="browser_assisted_capture",
                requirements=parsed.required_skills,
                modality="" if parsed.modality == "unknown" else parsed.modality,
                seniority=parsed.seniority,
            )
            tracker_ids.append(saved.id)
            if saved.id not in known_ids:
                known_ids.add(saved.id)
                new_count += 1
            record = self.capture_store.get(response.capture_id)
            if record is not None:
                self.capture_store.save(
                    record.model_copy(update={"status": "tracked", "tracker_id": saved.id})
                )
        return CompanionResponse(
            message=(
                f"{len(tracker_ids)} candidaturas processadas: {new_count} novas e "
                f"{len(tracker_ids) - new_count} já existentes."
            ),
            tracker_id=tracker_ids[-1],
        )

    def preview_project(self, payload: ProjectAnalysisPayload) -> ProjectCompanionResponse:
        """Analyze a public page without keeping anything: looking is not saving."""
        report = self._project_report(payload)
        if payload.analysis_result.get("use_ai") is True and self.app_bridge is not None:
            report = self.app_bridge.refine_project(payload, report)
        return ProjectCompanionResponse(
            message="Projeto analisado. Nada foi salvo.",
            report=report,
            saved_to_memory=False,
        )

    def analyze_project_capture(
        self, payload: ProjectAnalysisPayload, *, save_to_memory: bool = True
    ) -> ProjectCompanionResponse:
        """Analyze and optionally persist a public GitHub/project/portfolio capture.

        Saving never calls an AI provider: it keeps the report the person has already read, when
        there is one, and the reading by rules otherwise.
        """
        report = self._project_report(payload)
        extension_report = payload.analysis_result.get("extension_ai_report")
        if isinstance(extension_report, dict):
            report = _merge_extension_ai_report(report, extension_report)
        self.project_store.save(ProjectAnalysisRecord(payload=payload, report=report))
        if save_to_memory:
            self.memory.remember_project_analysis(report)
        return ProjectCompanionResponse(
            message="Projeto salvo no SotuHire.",
            report=report,
            saved_to_memory=save_to_memory,
        )

    def analyze_repository(
        self, request: CompanionRepositoryRequest
    ) -> CompanionRepositoryResponse:
        """Analyze with the provider and permissions saved in SotuHire; saves only the AI trace."""
        return CompanionRepositoryResponse(result=self._bridge().analyze_repository(request))

    def save_ai_feedback(self, request: CompanionFeedbackRequest) -> CompanionFeedbackResponse:
        return CompanionFeedbackResponse(feedback_id=self._bridge().save_feedback(request))

    def _bridge(self) -> AppBridge:
        if self.app_bridge is None:
            raise CompanionUnavailableError(
                "Este Companion foi iniciado sem os serviços do SotuHire. "
                "Inicie-o com python -m modules.local_api.server."
            )
        return self.app_bridge

    def _project_report(self, payload: ProjectAnalysisPayload) -> ProjectAnalysisReport:
        """The reading by rules: from GitHub's public API when it answers, else from the page."""
        use_github_api = payload.analysis_result.get("use_github_api") is True
        if payload.page_type == "github_repo" and use_github_api:
            try:
                github_report = analyze_github_repository(
                    payload.url or f"https://github.com/{payload.owner}/{payload.repo}",
                    fallback_payload=payload,
                )
                return project_report_from_github_analysis(github_report, payload)
            except GitHubAnalyzerError:
                pass
        return analyze_project(payload.model_copy(update={"provider_used": "local"}))

    def _resolve_record(self, request: CaptureActionRequest) -> CompanionCaptureRecord:
        if request.capture is not None:
            response = self.capture_job(request.capture)
            record = self.capture_store.get(response.capture_id)
        else:
            record = self.capture_store.get(request.capture_id)
        if record is None:
            raise KeyError("Captura não encontrada.")
        return record

    def _load_context(self) -> CompanionAnalysisContext:
        if not self.context_path.exists():
            return CompanionAnalysisContext()
        try:
            return CompanionAnalysisContext.model_validate_json(
                self.context_path.read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            return CompanionAnalysisContext()


@dataclass(frozen=True)
class _Route:
    method: str
    handler: str  # LocalCompanionService method
    request_model: type[BaseModel] | None = None


class _MalformedBody(Exception):
    """The body is not UTF-8 JSON."""


_PROJECT_ROUTE = _Route("POST", "analyze_project_capture", ProjectAnalysisPayload)
# The only paths answered without a credential (LocalCompanionApp._handle_public).
PUBLIC_PATHS = frozenset({"/health", "/pairing/start", "/pairing/complete"})
# Every route here requires a credential. tests/test_local_api_route_boundary.py walks this
# table (not a copy of it) and checks that every path the extension calls is declared.
AUTHENTICATED_ROUTES: dict[str, _Route] = {
    "/capture/status": _Route("GET", "context_summary"),
    "/capture/context-summary": _Route("GET", "context_summary"),
    "/handshake": _Route("POST", "handshake", CompanionHandshakeRequest),
    "/capture/job": _Route("POST", "capture_job", BrowserCapturePayload),
    "/capture/public-exam": _Route("POST", "capture_public_exam", BrowserCapturePayload),
    "/capture/analyze": _Route("POST", "analyze_capture", CaptureActionRequest),
    "/capture/tracker": _Route("POST", "track_capture", CaptureActionRequest),
    "/capture/applications": _Route("POST", "import_applications", ApplicationBatchPayload),
    "/capture/github-profile": _PROJECT_ROUTE,
    "/capture/github-repo": _PROJECT_ROUTE,
    "/capture/portfolio": _PROJECT_ROUTE,
    "/capture/project": _PROJECT_ROUTE,
    "/capture/repo-analysis": _PROJECT_ROUTE,
    "/capture/project-preview": _Route("POST", "preview_project", ProjectAnalysisPayload),
    "/capture/commit-analysis": _PROJECT_ROUTE,
    "/github/repo/analyze": _Route("POST", "analyze_repository", CompanionRepositoryRequest),
    "/ai/feedback": _Route("POST", "save_ai_feedback", CompanionFeedbackRequest),
}


# The extension stops waiting at 90 s (COMPANION_TIMEOUT_MS). Without a limit here, a slow read of
# GitHub led to a paid request whose answer nobody would see, and then to another one.
AI_SECONDS_PER_REQUEST = 75.0


class LocalCompanionApp:
    """Minimal request router shared by HTTP and unit tests."""

    def __init__(
        self,
        service: LocalCompanionService | None = None,
        *,
        token: str | None = None,
        auth: LocalAuthManager | None = None,
        policy: RequestPolicy | None = None,
    ) -> None:
        self.service = service or LocalCompanionService()
        self.token = configured_token() if token is None else token
        base = Path(os.getenv("SOTUHIRE_DATA_DIR", "data"))
        self.auth = auth or LocalAuthManager(
            installation_token=self.token,
            token_path=base / "security" / "companion-auth.json",
        )
        self.policy = policy or RequestPolicy()
        self._idempotency_lock = threading.Lock()
        self._idempotency_responses: dict[tuple[str, str], tuple[str, dict[str, object]]] = {}

    def handle(
        self,
        method: str,
        path: str,
        *,
        body: bytes = b"",
        client_host: str = "127.0.0.1",
        token: str = "",
        origin: str = "",
        idempotency_key: str = "",
    ) -> tuple[int, dict[str, object]]:
        """Route one request. Order is the security boundary.

        Locality, then the body size (bytes only, nothing decoded), then the public paths, then
        authentication; the body of a protected route is decoded and parsed only after the
        caller is authenticated, and the handler sees it only after it parsed as a JSON object
        within the depth and batch limits.
        """
        if not is_local_client(client_host):
            return 403, {"ok": False, "message": "A Local API aceita somente localhost."}
        if len(body) > self.policy.max_body_bytes:
            return 413, {"ok": False, "message": "O corpo da requisição excede o limite."}
        try:
            if path in PUBLIC_PATHS:
                return self._handle_public(method, path, body=body, origin=origin)
            if not self.is_authenticated(token, origin):
                return 401, {"ok": False, "message": "Pareamento local obrigatório."}
            route = AUTHENTICATED_ROUTES.get(path)
            if route is None:
                return 404, {"ok": False, "message": "Endpoint não encontrado."}
            if method != route.method:
                return 405, {"ok": False, "message": f"Use {route.method} em {path}."}
            recover_interrupted_restore()
            if route.request_model is None:  # reads: no body, no idempotency
                return 200, getattr(self.service, route.handler)().model_dump(mode="json")
            payload = self._parse_object(body)
            replay = self._idempotency_replay(path, body, idempotency_key)
            if replay is not None:
                return replay
            with ai_deadline(AI_SECONDS_PER_REQUEST):
                response = getattr(self.service, route.handler)(
                    route.request_model.model_validate(payload)
                )
            result = cast(dict[str, object], response.model_dump(mode="json"))
            self._remember_idempotent_response(path, body, idempotency_key, result)
            return 200, result
        except _MalformedBody:
            return 400, {"ok": False, "message": "Payload local inválido."}
        except RequestLimitError as exc:
            return exc.status_code, {"ok": False, "message": str(exc)}
        except PairingError as exc:
            return 401, {"ok": False, "message": str(exc)}
        except CompanionUnavailableError as exc:
            return 502, {"ok": False, "message": str(exc)}
        except JsonStoreError:
            return 503, {
                "ok": False,
                "message": "Os dados locais estão ocupados ou precisam de recuperação. Nada foi "
                "gravado; tente de novo ou abra Privacidade no SotuHire.",
            }
        except ValidationError as exc:
            # Pydantic answers in English and quotes what it was given; the person needs neither.
            fields = {str(error["loc"][-1]) for error in exc.errors() if error["loc"]}
            return 422, {
                "ok": False,
                "message": "A página trouxe dados que o SotuHire não aceita "
                f"({', '.join(sorted(fields))}). Nada foi salvo.",
            }
        except ValueError as exc:
            return 422, {"ok": False, "message": str(exc)}
        except KeyError as exc:
            return 404, {"ok": False, "message": str(exc)}

    def is_authenticated(self, token: str, origin: str) -> bool:
        return self.auth.authenticate_installation(token) or (
            bool(origin) and self.auth.authenticate_session(token, origin=origin)
        )

    def _handle_public(
        self, method: str, path: str, *, body: bytes, origin: str
    ) -> tuple[int, dict[str, object]]:
        expected = "GET" if path == "/health" else "POST"
        if method != expected:
            return 405, {"ok": False, "message": f"Use {expected} em {path}."}
        if path == "/health":
            return 200, self.service.health().model_dump(mode="json")
        if not _pairing_origin_allowed(origin):
            return 403, {"ok": False, "message": "Origem de pairing não autorizada."}
        if path == "/pairing/start":  # the body is not read
            challenge = self.auth.start_pairing(origin=origin, client_kind="extension")
            return 200, {
                "ok": True,
                "challenge_id": challenge.challenge_id,
                "proof": challenge.proof,
                "expires_in_seconds": self.auth.pairing_ttl_seconds,
            }
        payload = self._parse_object(body)
        credentials = self.auth.complete_pairing(
            challenge_id=str(payload.get("challenge_id", "")),
            proof=str(payload.get("proof", "")),
            origin=origin,
            client_kind="extension",
        )
        return 200, {
            "ok": True,
            "paired": True,
            "session_token": credentials.session_token,
            "expires_in_seconds": self.auth.session_ttl_seconds,
        }

    def _parse_object(self, body: bytes) -> dict[str, Any]:
        """Decode a bounded body into a JSON object, or raise; never called before auth."""
        try:
            payload = json.loads(body.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
            raise _MalformedBody from exc
        self.policy.validate_json(payload)
        if not isinstance(payload, dict):
            raise ValueError("O corpo deve ser um objeto JSON.")
        return payload

    def _idempotency_replay(
        self, path: str, body: bytes, idempotency_key: str
    ) -> tuple[int, dict[str, object]] | None:
        if not idempotency_key or not path.startswith("/capture/"):
            return None
        if not re.fullmatch(r"[A-Za-z0-9-]{12,120}", idempotency_key):
            return 400, {"ok": False, "message": "Idempotency key inválida."}
        fingerprint = hashlib.sha256(body).hexdigest()
        with self._idempotency_lock:
            cached = self._idempotency_responses.get((path, idempotency_key))
        if cached is None:
            return None
        cached_fingerprint, payload = cached
        if cached_fingerprint != fingerprint:
            return 409, {
                "ok": False,
                "message": "Idempotency key já usada com outro payload.",
            }
        return 200, deepcopy(payload)

    def _remember_idempotent_response(
        self,
        path: str,
        body: bytes,
        idempotency_key: str,
        payload: dict[str, object],
    ) -> None:
        if not idempotency_key or not path.startswith("/capture/"):
            return
        with self._idempotency_lock:
            self._idempotency_responses[(path, idempotency_key)] = (
                hashlib.sha256(body).hexdigest(),
                deepcopy(payload),
            )
            while len(self._idempotency_responses) > 500:
                self._idempotency_responses.pop(next(iter(self._idempotency_responses)))


def _pairing_origin_allowed(origin: str) -> bool:
    return companion_origin_allowed(origin)


def _merge_extension_ai_report(
    local: ProjectAnalysisReport,
    external: dict[str, object],
) -> ProjectAnalysisReport:
    """Keep deterministic scores while consuming reviewed qualitative extension output."""
    provider = str(external.get("provider_used", "")).strip().lower()
    if provider not in {"gemini", "openai", "anthropic", "local-browser", "local"}:
        provider = "local"

    def strings(key: str) -> list[str]:
        value = external.get(key, [])
        if not isinstance(value, list):
            return []
        return [
            sanitize_text(item, limit=2_000)
            for item in value[:20]
            if isinstance(item, str) and item.strip()
        ]

    updates: dict[str, object] = {"provider_used": provider}
    summary = external.get("summary")
    if isinstance(summary, str) and summary.strip():
        updates["summary"] = sanitize_text(summary, limit=5_000)
    for key in (
        "strengths",
        "weaknesses",
        "priority_recommendations",
        "resume_highlights",
    ):
        values = strings(key)
        if values:
            updates[key] = values
    stack = strings("stack")
    if stack:
        updates["stack"] = list(dict.fromkeys([*local.stack, *stack]))[:30]
    return local.model_copy(update=updates)


def _summary_int(summary: dict[str, object], key: str) -> int:
    value = summary.get(key, 0)
    return value if isinstance(value, int) else 0
