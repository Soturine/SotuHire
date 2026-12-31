"""Application-facing operations for local job tracking."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from modules.core.collection_method import CollectionMethod
from modules.core.opportunity_identity import same_opportunity, source_domain
from modules.memory import CareerMemory, MemoryStore
from modules.parsers.job_description_parser import parse_job_description
from modules.schemas.job_analysis import JobAnalysisSchema
from modules.schemas.resume_tailor import ResumeTailorOutput
from modules.storage.applications import ApplicationRecord, ApplicationRepository
from modules.storage.database import default_data_dir
from modules.storage.json_recovery import JsonStoreError
from modules.storage.models import StoredAnalysis, utc_now
from modules.storage.snapshots import AnalysisSnapshot, JobSnapshot, ResumeSnapshot, SnapshotStore
from modules.tracker.dashboard import was_compared
from modules.tracker.legacy_cards import adopt_legacy_cards
from modules.tracker.status import JobStatus

LOGGER = logging.getLogger("sotuhire.tracker")

# Only these stages may be recomputed by an analysis; every later one was set by the person.
PRE_APPLICATION = frozenset({JobStatus.FOUND, JobStatus.ANALYZED, JobStatus.GOOD_FIT})


class JobTracker:
    """Create, update, and retrieve local application records."""

    def __init__(self, data_dir: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else default_data_dir()
        self.database_path = self.data_dir / "sotuhire.db"
        self._applications = ApplicationRepository(self.database_path)
        self.memory = CareerMemory(MemoryStore(self.data_dir / "memory" / "career-memory.jsonl"))

    @property
    def applications(self) -> ApplicationRepository:
        """The cards, after the ones of the first versions entered (see ``legacy_cards``)."""
        try:
            adopt_legacy_cards(self.data_dir, self.database_path, _application_from_stored)
        except JsonStoreError:
            if not self._applications.list(limit=1):
                raise  # an empty list would say that there are no cards
            LOGGER.warning("O arquivo antigo de candidaturas está danificado", exc_info=True)
        return self._applications

    def add_analysis(
        self,
        analysis: JobAnalysisSchema,
        job_title: str = "",
        company: str = "",
        modality: str = "",
        seniority: str = "",
        tailor: ResumeTailorOutput | None = None,
        notes: str = "",
        origin_note: str = "",
        privacy_acknowledged: bool = False,
        source_url: str = "",
        collection_method: CollectionMethod = "manual_url",
        requirements: list[str] | None = None,
        job_text: str = "",
        resume_text: str = "",
        profile_id: str = "default",
        resume_variant_id: str = "master",
        source_capture_id: str = "",
        trace: dict[str, Any] | None = None,
        existing_job_snapshot_id: str = "",
        existing_resume_snapshot_id: str = "",
    ) -> StoredAnalysis:
        """Store a reviewed analysis without raw resume or vacancy text.

        ``notes`` are the person's words; ``origin_note`` is ours, and only opens an empty card.
        """
        existing = self.find_same(job_title, company, source_url)
        if existing is not None:
            # saved again without a comparison: the one it had stays
            if not was_compared(analysis):
                analysis = existing.analysis
            previous_status = existing.status
            status = existing.status
            if status in PRE_APPLICATION:
                status = JobStatus.GOOD_FIT if analysis.should_apply() else JobStatus.ANALYZED
            now = utc_now()
            candidate = existing.model_copy(
                update={
                    "job_title": job_title or existing.job_title,
                    "company": company or existing.company,
                    "modality": modality or existing.modality,
                    "seniority": seniority or existing.seniority,
                    "source_url": source_url or existing.source_url,
                    "source_urls": _merge_sources(
                        existing.source_urls or [existing.source_url], source_url
                    ),
                    "source_domains": _merge_domains(
                        existing.source_domains, existing.source_url, source_url
                    ),
                    "collection_method": collection_method,
                    "requirements": requirements
                    or list(analysis.missing_keywords)
                    or existing.requirements,
                    "analysis": analysis,
                    "tailor": tailor or existing.tailor,
                    "notes": _with_note(existing.notes, notes) or origin_note,
                    "privacy_acknowledged": privacy_acknowledged or existing.privacy_acknowledged,
                    "status": status,
                    "stage_history": _with_stage(
                        existing.stage_history, previous_status, status, now
                    ),
                    "updated_at": now,
                    "source_capture_id": source_capture_id or existing.source_capture_id,
                },
            )
            _require_privacy(candidate)
            saved = candidate
            saved = self._persist_reliable_state(
                saved,
                job_text=job_text,
                resume_text=resume_text,
                profile_id=profile_id,
                resume_variant_id=resume_variant_id,
                trace=trace,
                existing_job_snapshot_id=existing_job_snapshot_id,
                existing_resume_snapshot_id=existing_resume_snapshot_id,
                read=existing,
                origin_note=origin_note,
            )
            self._remember(
                self.memory.remember_analysis,
                analysis,
                job_title=saved.job_title,
                company=saved.company,
                source_id=saved.id,
            )
            if saved.status != previous_status:
                self._remember(
                    self.memory.remember_tracker_event,
                    record_id=saved.id,
                    status=saved.status.value,
                    job_title=saved.job_title,
                    company=saved.company,
                )
            return saved
        record = StoredAnalysis(
            job_title=job_title,
            company=company,
            modality=modality,
            seniority=seniority,
            status=JobStatus.GOOD_FIT if analysis.should_apply() else JobStatus.ANALYZED,
            analysis=analysis,
            tailor=tailor,
            notes=notes or origin_note,
            privacy_acknowledged=privacy_acknowledged,
            source_url=source_url,
            source_urls=_merge_sources([], source_url),
            source_domains=_merge_domains([], source_url),
            collection_method=collection_method,
            requirements=requirements or list(analysis.missing_keywords),
            source_capture_id=source_capture_id,
        )
        _require_privacy(record)
        saved = record
        saved = self._persist_reliable_state(
            saved,
            job_text=job_text,
            resume_text=resume_text,
            profile_id=profile_id,
            resume_variant_id=resume_variant_id,
            trace=trace,
            existing_job_snapshot_id=existing_job_snapshot_id,
            existing_resume_snapshot_id=existing_resume_snapshot_id,
        )
        self._remember(
            self.memory.remember_analysis,
            analysis,
            job_title=job_title,
            company=company,
            source_id=saved.id,
        )
        self._remember(
            self.memory.remember_opportunity,
            title=job_title,
            company=company,
            source_id=saved.id,
            details=notes,
            tags=[modality, seniority, analysis.recommendation],
        )
        self._remember(
            self.memory.remember_tracker_event,
            record_id=saved.id,
            status=saved.status.value,
            job_title=job_title,
            company=company,
        )
        return saved

    def change_status(self, record_id: str, status: JobStatus | str) -> StoredAnalysis:
        """Change a record status after validating the target state."""
        target = JobStatus(status)
        previous: list[JobStatus] = []

        def move(record: StoredAnalysis) -> StoredAnalysis:
            previous.append(record.status)
            now = utc_now()
            return record.model_copy(
                update={
                    "status": target,
                    "updated_at": now,
                    "stage_history": _with_stage(record.stage_history, record.status, target, now),
                }
            )

        saved = self._change_record(record_id, move)
        if previous[-1] != target:
            self._remember_stage(saved)
        return saved

    def add_existing_application(
        self,
        *,
        job_title: str,
        company: str = "",
        source_url: str = "",
        notes: str = "",
        collection_method: CollectionMethod = "browser_assisted_capture",
        requirements: list[str] | None = None,
        modality: str = "",
        seniority: str = "",
        source_capture_id: str = "",
    ) -> StoredAnalysis:
        """Save a vacancy the user already applied to, including LinkedIn applications."""
        analysis = JobAnalysisSchema(
            match_score=0,
            ats_score=0,
            opportunity_fit_score=0,
            risk_score=0,
            recommendation="save_for_later",
        )
        existing = self.find_same(job_title, company, source_url)
        if existing is not None:
            # An interview, offer or rejection already implies the application; never step back.
            advances = existing.status in {*PRE_APPLICATION, JobStatus.ARCHIVED}
            status = JobStatus.APPLIED if advances else existing.status
            applied_at = existing.applied_at or utc_now()
            saved = existing.model_copy(
                update={
                    "status": status,
                    "source_url": existing.source_url or source_url,
                    "source_urls": _merge_sources(
                        existing.source_urls or [existing.source_url], source_url
                    ),
                    "source_domains": _merge_domains(
                        existing.source_domains, existing.source_url, source_url
                    ),
                    "requirements": _merge_unique(existing.requirements, requirements or []),
                    "modality": existing.modality or modality,
                    "seniority": existing.seniority or seniority,
                    "updated_at": utc_now(),
                    "applied_at": applied_at,
                    "source_capture_id": source_capture_id or existing.source_capture_id,
                    "stage_history": _with_stage(
                        existing.stage_history, existing.status, status, applied_at
                    ),
                },
            )
            saved = self._persist_reliable_state(saved, read=existing)
            if saved.status != existing.status:
                self._remember_stage(saved)
            return saved
        applied_at = utc_now()
        record = StoredAnalysis(
            job_title=job_title,
            company=company,
            status=JobStatus.APPLIED,
            analysis=analysis,
            notes=notes or f"Candidatura já realizada. Fonte: {source_url}",
            privacy_acknowledged=True,
            source_url=source_url,
            source_urls=_merge_sources([], source_url),
            source_domains=_merge_domains([], source_url),
            collection_method=collection_method,
            requirements=requirements or [],
            modality=modality,
            seniority=seniority,
            source_capture_id=source_capture_id,
            applied_at=applied_at,
            stage_history=[{"status": JobStatus.APPLIED.value, "at": applied_at.isoformat()}],
        )
        saved = record
        saved = self._persist_reliable_state(saved)
        self._remember(
            self.memory.remember_opportunity,
            title=job_title,
            company=company,
            source="existing_application",
            source_id=saved.id,
            details=saved.notes,
            tags=["applied"],
        )
        self._remember(
            self.memory.remember_tracker_event,
            record_id=saved.id,
            status=JobStatus.APPLIED.value,
            job_title=job_title,
            company=company,
        )
        return saved

    def list_analyses(self) -> list[StoredAnalysis]:
        """Return every card, newest first."""
        records = [
            _stored_from_application(item) for item in self.applications.list_all() if item.payload
        ]
        return [item for item in records if item is not None]

    def update_notes(self, record_id: str, notes: str) -> StoredAnalysis:
        return self._change_record(
            record_id,
            lambda record: record.model_copy(update={"notes": notes, "updated_at": utc_now()}),
        )

    def get(self, record_id: str) -> StoredAnalysis | None:
        """Return one card by id."""
        return self._get_record(record_id)

    def _change_record(
        self, record_id: str, change: Callable[[StoredAnalysis], StoredAnalysis]
    ) -> StoredAnalysis:
        """Apply a change to the current card, keeping fields other modules own."""

        def apply(current: ApplicationRecord) -> ApplicationRecord:
            stored = _stored_from_application(current)
            if stored is None:
                raise KeyError(f"Análise não encontrada: {record_id}")
            return _application_from_stored(change(stored), current)

        saved = self.applications.update(record_id, apply)
        result = _stored_from_application(saved) if saved is not None else None
        if result is None:
            raise KeyError(f"Análise não encontrada: {record_id}")
        return result

    def _remember_stage(self, record: StoredAnalysis) -> None:
        self._remember(
            self.memory.remember_tracker_event,
            record_id=record.id,
            status=record.status.value,
            job_title=record.job_title,
            company=record.company,
        )

    def _remember(self, event: Callable[..., object], *args: Any, **details: Any) -> None:
        """Mirror a committed card into career memory; the card stays valid if that fails."""
        try:
            event(*args, **details)
        except JsonStoreError as exc:
            LOGGER.warning("Card saved without its memory event: %s", type(exc).__name__)

    def _persist_reliable_state(
        self,
        record: StoredAnalysis,
        *,
        job_text: str = "",
        resume_text: str = "",
        profile_id: str = "default",
        resume_variant_id: str = "master",
        trace: dict[str, Any] | None = None,
        existing_job_snapshot_id: str = "",
        existing_resume_snapshot_id: str = "",
        read: StoredAnalysis | None = None,
        origin_note: str = "",
    ) -> StoredAnalysis:
        """Link the mutable tracker card to immutable evidence snapshots."""
        snapshots = SnapshotStore(self.database_path)
        job_snapshot = (
            snapshots.get_job(existing_job_snapshot_id) if existing_job_snapshot_id else None
        )
        if job_snapshot is None:
            job_snapshot = snapshots.create_job(
                JobSnapshot(
                    opportunity_id=record.id,
                    title=record.job_title,
                    organization=record.company,
                    location=parse_job_description(job_text).location,
                    description=job_text or record.notes,
                    source_url=record.source_url,
                    source_refs=record.source_urls,
                    source_kind=record.collection_method,
                    raw_text=job_text,
                    structured_data={
                        "requirements": record.requirements,
                        "seniority": record.seniority,
                        "modality": record.modality,
                    },
                )
            )
        resume_snapshot = (
            snapshots.get_resume(existing_resume_snapshot_id)
            if existing_resume_snapshot_id
            else None
        )
        if resume_snapshot is None and resume_text.strip():
            resume_snapshot = snapshots.create_resume(
                ResumeSnapshot(
                    profile_id=profile_id,
                    resume_variant_id=(resume_variant_id if resume_variant_id != "master" else ""),
                    document_kind="variant" if resume_variant_id != "master" else "legacy",
                    title="Currículo usado na análise",
                    content=resume_text,
                )
            )
        metadata = trace or {}
        analysis_snapshot = snapshots.create_analysis(
            AnalysisSnapshot(
                analysis_type="match",
                job_snapshot_id=job_snapshot.snapshot_id,
                resume_snapshot_id=resume_snapshot.snapshot_id if resume_snapshot else "",
                provider_requested=str(metadata.get("provider_requested", "local")),
                provider_used=str(metadata.get("provider_used", "local")),
                model_requested=str(metadata.get("model_requested", "local")),
                model_used=str(metadata.get("model_used", "local")),
                prompt_id=str(metadata.get("prompt_id", "requirement_review_v1")),
                prompt_version=str(metadata.get("prompt_version", "1.0.0")),
                fallback_used=bool(metadata.get("fallback_used", False)),
                result=record.analysis.model_dump(mode="json"),
                evidence_used=list(record.analysis.evidence_used),
                source_refs=record.source_urls,
            )
        )
        ats_snapshot = snapshots.create_analysis(
            AnalysisSnapshot(
                analysis_type="ats",
                job_snapshot_id=job_snapshot.snapshot_id,
                resume_snapshot_id=resume_snapshot.snapshot_id if resume_snapshot else "",
                provider_requested=str(metadata.get("provider_requested", "local")),
                provider_used=str(metadata.get("provider_used", "local")),
                model_requested=str(metadata.get("model_requested", "local")),
                model_used=str(metadata.get("model_used", "local")),
                prompt_id=str(metadata.get("prompt_id", "requirement_review_v1")),
                prompt_version=str(metadata.get("prompt_version", "1.0.0")),
                fallback_used=bool(metadata.get("fallback_used", False)),
                result={
                    "ats_score": record.analysis.ats_score,
                    "present": record.analysis.ats_present_keywords,
                    "missing_without_evidence": record.analysis.ats_missing_without_evidence,
                },
                evidence_used=list(record.analysis.evidence_used),
                source_refs=record.source_urls,
            )
        )
        tailored_snapshot_id = record.tailored_resume_snapshot_id
        if record.tailor is not None:
            tailored = snapshots.create_resume(
                ResumeSnapshot(
                    profile_id=profile_id,
                    resume_variant_id=f"tailored-{record.id}",
                    document_kind="variant",
                    title=f"Currículo ajustado para {record.job_title or 'oportunidade'}",
                    content=record.tailor.model_dump_json(indent=2),
                    structured_sections=record.tailor.model_dump(mode="json"),
                )
            )
            tailored_snapshot_id = tailored.snapshot_id
        stage_history = record.stage_history or [
            {"status": record.status.value, "at": record.created_at.isoformat()}
        ]
        linked = record.model_copy(
            update={
                "job_snapshot_id": job_snapshot.snapshot_id,
                "resume_snapshot_id": (
                    resume_snapshot.snapshot_id if resume_snapshot else record.resume_snapshot_id
                ),
                "tailored_resume_snapshot_id": tailored_snapshot_id,
                "match_analysis_snapshot_id": analysis_snapshot.snapshot_id,
                "ats_analysis_snapshot_id": ats_snapshot.snapshot_id,
                "stage_history": stage_history,
            }
        )
        return self._persist_application(linked, read, origin_note)

    def _persist_application(
        self, record: StoredAnalysis, read: StoredAnalysis | None, origin_note: str = ""
    ) -> StoredAnalysis:
        """Write the card; ``read`` is how it was when this change was prepared."""

        def apply(current: ApplicationRecord) -> ApplicationRecord:
            now = _stored_from_application(current)
            merged = _keep_newer_edits(record, read, now, origin_note) if read and now else record
            return _application_from_stored(merged, current)

        saved = self.applications.update(record.id, apply)
        if saved is None:
            saved = self.applications.save(_application_from_stored(record))
        return _stored_from_application(saved) or record

    def find_same(
        self,
        job_title: str,
        company: str,
        source_url: str,
    ) -> StoredAnalysis | None:
        for record in self.list_analyses():
            record_urls = record.source_urls or ([record.source_url] if record.source_url else [])
            if same_opportunity(
                left_title=record.job_title,
                left_company=record.company,
                left_urls=record_urls,
                right_title=job_title,
                right_company=company,
                right_url=source_url,
            ):
                return record
        return None

    def _get_record(self, record_id: str) -> StoredAnalysis | None:
        application = self.applications.get(record_id)
        if application is None or not application.payload:
            return None
        return _stored_from_application(application)


def _require_privacy(record: StoredAnalysis) -> None:
    if not record.privacy_acknowledged:
        raise ValueError("Confirme o aviso de privacidade antes de salvar.")


def _with_note(existing: str, note: str) -> str:
    """Add what the person wrote now to what they had written; never replace it."""
    if not note or set(note.splitlines()) <= set(existing.splitlines()):
        return existing
    return f"{existing.rstrip()}\n{note}" if existing.strip() else note


def _keep_newer_edits(
    change: StoredAnalysis, read: StoredAnalysis, now: StoredAnalysis, origin_note: str
) -> StoredAnalysis:
    """Apply only what ``change`` altered since ``read``; edits saved meanwhile win."""
    edited = {
        name: getattr(now, name)
        for name in StoredAnalysis.model_fields
        if name != "updated_at" and getattr(now, name) != getattr(read, name)
    }
    if "notes" in edited and change.notes.startswith(read.notes):
        added = change.notes.removeprefix(read.notes).strip()
        if added != origin_note or not now.notes:
            edited["notes"] = _with_note(now.notes, added)
    return change.model_copy(update=edited)


def _with_stage(
    history: list[dict[str, str]], previous: JobStatus, current: JobStatus, at: datetime
) -> list[dict[str, str]]:
    if previous == current:
        return history
    return [*history, {"status": current.value, "at": at.isoformat()}]


_PREPARATION_LINKS = (
    "application_lab_session_id",
    "readiness_report_id",
    "resume_variant_id",
    "application_kit_id",
    "action_plan_id",
    "lab_analysis_snapshot_id",
    "readiness_analysis_snapshot_id",
    "tailor_analysis_snapshot_id",
    "analysis_bundle_id",
    "application_kit_snapshot_id",
    "dependency_hash",
)


def attach_preparation(
    current: ApplicationRecord, prepared: ApplicationRecord
) -> ApplicationRecord:
    """Give an existing card the analysis and documents of a preparation.

    What the person did with the card stays: its notes, dates, contacts, outcome and any stage
    from the application on.
    """
    links = {name: getattr(prepared, name) for name in _PREPARATION_LINKS}
    card = _stored_from_application(current)
    fresh = _stored_from_application(prepared)
    if card is None or fresh is None:
        return prepared.model_copy(update={"created_at": current.created_at})
    status = fresh.status if card.status in PRE_APPLICATION else card.status
    merged = card.model_copy(
        update={
            "analysis": fresh.analysis,
            "requirements": fresh.requirements or card.requirements,
            "job_snapshot_id": fresh.job_snapshot_id,
            "resume_snapshot_id": fresh.resume_snapshot_id,
            "match_analysis_snapshot_id": fresh.match_analysis_snapshot_id,
            "ats_analysis_snapshot_id": fresh.ats_analysis_snapshot_id,
            "source_capture_id": card.source_capture_id or fresh.source_capture_id,
            "status": status,
            "stage_history": _with_stage(card.stage_history, card.status, status, fresh.updated_at),
            "updated_at": fresh.updated_at,
        }
    )
    base = current.model_copy(
        update={
            **links,
            "payload": {
                **current.payload,
                "application_lab": prepared.payload.get("application_lab", {}),
            },
        }
    )
    return _application_from_stored(merged, base)


def _application_from_stored(
    record: StoredAnalysis, current: ApplicationRecord | None = None
) -> ApplicationRecord:
    """Project a card onto its row, preserving Lab links and payload keys it does not own."""
    base = current or ApplicationRecord(id=record.id, created_at=record.created_at)
    return base.model_copy(
        update={
            "job_snapshot_id": record.job_snapshot_id,
            "resume_snapshot_id": record.resume_snapshot_id,
            "tailored_resume_snapshot_id": record.tailored_resume_snapshot_id,
            "match_analysis_snapshot_id": record.match_analysis_snapshot_id,
            "ats_analysis_snapshot_id": record.ats_analysis_snapshot_id,
            "source_capture_id": record.source_capture_id,
            "job_title": record.job_title,
            "organization": record.company,
            "source_url": record.source_url,
            "status": record.status.value,
            "applied_at": record.applied_at,
            "stage_history": record.stage_history,
            "contact_history": record.contact_history,
            "interview_notes": record.interview_notes,
            "follow_up_at": record.follow_up_at,
            "outcome": record.outcome,
            "outcome_reason": record.outcome_reason,
            "payload": {**base.payload, **record.model_dump(mode="json")},
            "updated_at": record.updated_at,
        }
    )


def _stored_from_application(record: ApplicationRecord) -> StoredAnalysis | None:
    try:
        return StoredAnalysis.model_validate(
            {
                key: value
                for key, value in record.payload.items()
                if key in StoredAnalysis.model_fields
            }
        )
    except ValueError:
        return None


def _merge_unique(current: list[str], incoming: list[str]) -> list[str]:
    return list(
        dict.fromkeys([*(item for item in current if item), *(item for item in incoming if item)])
    )


def _merge_sources(current: list[str], source_url: str) -> list[str]:
    return _merge_unique(current, [source_url])


def _merge_domains(current: list[str], *source_urls: str) -> list[str]:
    return _merge_unique(current, [source_domain(url) for url in source_urls])
