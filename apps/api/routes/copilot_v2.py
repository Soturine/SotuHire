"""SotuHire v2 Career Cockpit, evidence, portfolio and approval APIs."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from modules.copilot_v2 import CareerCopilot, CareerStateEngine, CopilotRepository
from modules.copilot_v2.models import (
    CopilotContextReceipt,
    CopilotPlan,
    EvidenceEdge,
    EvidenceNode,
    EvidenceNodeType,
    EvidenceRelationType,
    PortfolioItem,
    PortfolioType,
    ProposedAction,
    ReviewStatus,
)
from modules.copilot_v2.profile_facts import PREFIX, as_node, filter_nodes, profile_nodes
from modules.copilot_v2.repository import utc_now
from modules.copilot_v2.search import SearchHit, rank
from modules.evidence.models import EvidenceReviewStatus
from modules.profile.service import UniversalCareerProfileService
from modules.tracker.job_tracker import JobTracker
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from apps.api.routes.responses import ok
from apps.api.schemas.common import ApiEnvelope
from apps.api.services.ai_settings import get_ai_runtime

router = APIRouter(prefix="/api/v2", tags=["career-copilot-v2"])


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceNodeCreate(StrictRequest):
    node_id: str = ""
    node_type: EvidenceNodeType
    title: str = Field(min_length=1, max_length=240)
    summary: str = Field(default="", max_length=10_000)
    payload: dict[str, Any] = Field(default_factory=dict)
    source_refs: list[str] = Field(default_factory=list, max_length=100)
    confidence: float = Field(default=0, ge=0, le=1)
    sensitive: bool = False


class EvidenceReviewRequest(StrictRequest):
    review_status: ReviewStatus


class EvidenceEdgeCreate(StrictRequest):
    edge_id: str = ""
    source_id: str
    target_id: str
    relation_type: EvidenceRelationType
    evidence_refs: list[str] = Field(default_factory=list)
    source_refs: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0, ge=0, le=1)


class PortfolioItemCreate(StrictRequest):
    portfolio_item_id: str = ""
    title: str = Field(min_length=1, max_length=240)
    type: PortfolioType
    description: str = Field(default="", max_length=20_000)
    role: str = Field(default="", max_length=240)
    links: list[HttpUrl] = Field(default_factory=list, max_length=20)
    skills: list[str] = Field(default_factory=list, max_length=100)
    tools: list[str] = Field(default_factory=list, max_length=100)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    source_refs: list[str] = Field(default_factory=list, max_length=100)
    visibility: str = Field(default="private", pattern="^(private|exportable|public-link)$")


class PortfolioItemUpdate(StrictRequest):
    """What the person edits; source, review state and creation date are kept."""

    title: str = Field(min_length=1, max_length=240)
    type: PortfolioType
    description: str = Field(default="", max_length=20_000)
    role: str = Field(default="", max_length=240)
    links: list[HttpUrl] = Field(default_factory=list, max_length=20)
    skills: list[str] = Field(default_factory=list, max_length=100)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)
    visibility: str = Field(default="private", pattern="^(private|exportable|public-link)$")


class ProposalCreate(StrictRequest):
    tool_id: str
    input: dict[str, Any]
    reason: str = Field(min_length=1, max_length=2_000)
    evidence_refs: list[str] = Field(default_factory=list, max_length=100)


class CopilotPlanCreate(StrictRequest):
    intent: str = Field(min_length=1, max_length=4_000)
    use_ai: bool = Field(
        default=False,
        description="Ask the configured model for the goal when the rules recognize none.",
    )


class GlobalSearchResult(StrictRequest):
    entity_type: str
    entity_id: str
    title: str
    subtitle: str = ""
    route: str
    review_status: str = ""


def _repository() -> CopilotRepository:
    return CopilotRepository()


def _copilot() -> CareerCopilot:
    return CareerCopilot()


@router.get("/career-state", response_model=ApiEnvelope[dict[str, Any]])
def career_state(persist: bool = False) -> ApiEnvelope[dict[str, Any]]:
    state = CareerStateEngine().build(persist=persist)
    return ok(state.model_dump(mode="json"))


@router.get("/evidence", response_model=ApiEnvelope[list[EvidenceNode]])
def list_evidence(
    review_status: ReviewStatus | None = None,
    node_type: EvidenceNodeType | None = None,
    query: str = Query(default="", max_length=200),
    limit: int = Query(default=200, ge=1, le=1_000),
) -> ApiEnvelope[list[EvidenceNode]]:
    facts = filter_nodes(
        profile_nodes(UniversalCareerProfileService().get_profile()),
        review_status=review_status,
        node_type=node_type,
        query=query,
    )
    stored = _repository().list_nodes(
        review_status=review_status, node_type=node_type, query=query, limit=limit
    )
    rows = sorted([*facts, *stored], key=lambda node: node.updated_at, reverse=True)
    return ok(rows[:limit])


@router.post("/evidence", status_code=201, response_model=ApiEnvelope[EvidenceNode])
def create_evidence(payload: EvidenceNodeCreate) -> ApiEnvelope[EvidenceNode]:
    now = utc_now()
    node = EvidenceNode(
        node_id=payload.node_id or uuid4().hex,
        node_type=payload.node_type,
        title=payload.title,
        summary=payload.summary,
        payload=payload.payload,
        source_refs=payload.source_refs or ["manual:user"],
        confidence=payload.confidence,
        sensitive=payload.sensitive,
        created_at=now,
        updated_at=now,
    )
    return ok(_repository().save_node(node))


@router.patch("/evidence/{node_id}/review", response_model=ApiEnvelope[EvidenceNode])
def review_evidence(node_id: str, payload: EvidenceReviewRequest) -> ApiEnvelope[EvidenceNode]:
    try:
        if node_id.startswith(PREFIX):
            item = UniversalCareerProfileService().review_item(
                node_id.removeprefix(PREFIX), EvidenceReviewStatus(payload.review_status)
            )
            return ok(as_node(item))
        return ok(_repository().review_node(node_id, payload.review_status))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Evidência não encontrada.") from exc


@router.get("/evidence/edges", response_model=ApiEnvelope[list[EvidenceEdge]])
def list_edges(
    node_id: str = Query(default="", max_length=128),
) -> ApiEnvelope[list[EvidenceEdge]]:
    return ok(_repository().list_edges(node_id=node_id))


@router.post("/evidence/edges", status_code=201, response_model=ApiEnvelope[EvidenceEdge])
def create_edge(payload: EvidenceEdgeCreate) -> ApiEnvelope[EvidenceEdge]:
    repository = _repository()
    if not repository.get_node(payload.source_id) or not repository.get_node(payload.target_id):
        raise HTTPException(status_code=404, detail="Uma das evidências da relação não existe.")
    now = utc_now()
    edge = EvidenceEdge(
        edge_id=payload.edge_id or uuid4().hex,
        source_id=payload.source_id,
        target_id=payload.target_id,
        relation_type=payload.relation_type,
        evidence_refs=payload.evidence_refs,
        source_refs=payload.source_refs,
        confidence=payload.confidence,
        created_at=now,
        updated_at=now,
    )
    return ok(repository.save_edge(edge))


@router.get("/portfolio", response_model=ApiEnvelope[list[PortfolioItem]])
def list_portfolio() -> ApiEnvelope[list[PortfolioItem]]:
    return ok(_repository().list_portfolio_items())


@router.post("/portfolio", status_code=201, response_model=ApiEnvelope[PortfolioItem])
def create_portfolio_item(payload: PortfolioItemCreate) -> ApiEnvelope[PortfolioItem]:
    now = utc_now()
    item = PortfolioItem(
        portfolio_item_id=payload.portfolio_item_id or uuid4().hex,
        title=payload.title,
        type=payload.type,
        description=payload.description,
        role=payload.role,
        links=payload.links,
        skills=payload.skills,
        tools=payload.tools,
        evidence_refs=payload.evidence_refs,
        source_refs=payload.source_refs or ["manual:user"],
        visibility=payload.visibility,
        created_at=now,
        updated_at=now,
    )
    return ok(_repository().save_portfolio_item(item))


@router.put("/portfolio/{item_id}", response_model=ApiEnvelope[PortfolioItem])
def update_portfolio_item(item_id: str, payload: PortfolioItemUpdate) -> ApiEnvelope[PortfolioItem]:
    repository = _repository()
    current = repository.get_portfolio_item(item_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Projeto não encontrado no portfólio.")
    changed = {name: getattr(payload, name) for name in PortfolioItemUpdate.model_fields}
    return ok(
        repository.save_portfolio_item(
            current.model_copy(update={**changed, "updated_at": utc_now()})
        )
    )


@router.delete("/portfolio/{item_id}", response_model=ApiEnvelope[dict[str, bool]])
def delete_portfolio_item(item_id: str) -> ApiEnvelope[dict[str, bool]]:
    if not _repository().delete_portfolio_item(item_id):
        raise HTTPException(status_code=404, detail="Projeto não encontrado no portfólio.")
    return ok({"deleted": True})


@router.get("/approvals", response_model=ApiEnvelope[list[ProposedAction]])
def approval_queue(
    status: str = Query(default="", max_length=20),
) -> ApiEnvelope[list[ProposedAction]]:
    return ok(_repository().list_proposals(status=status))


@router.post("/approvals", status_code=201, response_model=ApiEnvelope[ProposedAction])
def create_proposal(payload: ProposalCreate) -> ApiEnvelope[ProposedAction]:
    try:
        return ok(
            _copilot().propose(
                payload.tool_id,
                payload.input,
                reason=payload.reason,
                evidence_refs=payload.evidence_refs,
            )
        )
    except (KeyError, ValueError, PermissionError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/approvals/{proposal_id}/approve", response_model=ApiEnvelope[ProposedAction])
def approve_proposal(proposal_id: str) -> ApiEnvelope[ProposedAction]:
    return _proposal_transition(lambda: _copilot().approve(proposal_id))


@router.post("/approvals/{proposal_id}/reject", response_model=ApiEnvelope[ProposedAction])
def reject_proposal(proposal_id: str) -> ApiEnvelope[ProposedAction]:
    return _proposal_transition(lambda: _copilot().reject(proposal_id))


@router.post("/approvals/{proposal_id}/execute", response_model=ApiEnvelope[dict[str, Any]])
def execute_proposal(proposal_id: str) -> ApiEnvelope[dict[str, Any]]:
    return _proposal_transition(lambda: _copilot().execute(proposal_id))


@router.post("/approvals/{proposal_id}/undo", response_model=ApiEnvelope[ProposedAction])
def undo_proposal(proposal_id: str) -> ApiEnvelope[ProposedAction]:
    return _proposal_transition(lambda: _copilot().undo(proposal_id))


@router.post("/copilot/plans", status_code=201, response_model=ApiEnvelope[CopilotPlan])
def create_plan(payload: CopilotPlanCreate) -> ApiEnvelope[CopilotPlan]:
    """``use_ai`` is asked for in each plan, never remembered; only the sentence is sent."""
    runtime = get_ai_runtime("career_advice") if payload.use_ai else None
    asked = runtime if runtime and runtime.use_ai and runtime.provider_name != "local" else None
    return ok(_copilot().plan(payload.intent, asked.provider if asked else None))


@router.post("/copilot/plans/{plan_id}/{action}", response_model=ApiEnvelope[CopilotPlan])
def transition_plan(plan_id: str, action: str) -> ApiEnvelope[CopilotPlan]:
    try:
        return ok(_copilot().transition_plan(plan_id, action))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Plano não encontrado.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/copilot/tools", response_model=ApiEnvelope[list[dict[str, Any]]])
def list_tools() -> ApiEnvelope[list[dict[str, Any]]]:
    tools = [
        {
            "tool_id": tool.tool_id,
            "description": tool.description,
            "input_schema": tool.input_schema.model_json_schema(),
            "output_schema": tool.output_schema,
            "read_only": tool.read_only,
            "requires_approval": tool.requires_approval,
            "risk_level": tool.risk_level,
            "domain": tool.domain,
            "category": tool.category,
        }
        for tool in _copilot().registry.list()
    ]
    return ok(tools)


@router.get("/copilot/context-preview", response_model=ApiEnvelope[CopilotContextReceipt])
def context_preview(
    purpose: str = Query(min_length=1, max_length=100), external_share: bool = False
) -> ApiEnvelope[CopilotContextReceipt]:
    return ok(_copilot().context_receipt(purpose=purpose, external_share=external_share))


@router.get("/audit", response_model=ApiEnvelope[list[dict[str, Any]]])
def audit_log(limit: int = Query(default=100, ge=1, le=1_000)) -> ApiEnvelope[list[dict[str, Any]]]:
    return ok(_repository().list_audit_events(limit=limit))


@router.get("/search", response_model=ApiEnvelope[list[GlobalSearchResult]])
def universal_search(
    query: str = Query(min_length=2, max_length=200),
) -> ApiEnvelope[list[GlobalSearchResult]]:
    """Search the person's local data, accent- and case-insensitive (see ``search.fold``).

    Covers evidence, portfolio, confirmed non-sensitive Profile facts and tracked applications.
    SQLite ``LIKE`` is accent-sensitive, so the text is matched here, over every record: a cut on
    how many were read would hide the oldest ones without saying so.
    """
    profile = UniversalCareerProfileService().get_profile()
    candidates: list[tuple[SearchHit, tuple[str, ...]]] = [
        (
            SearchHit(
                record.entity_type,
                record.entity_id,
                record.title,
                record.kind,
                f"/{record.entity_type}",
                record.review_status,
            ),
            (record.text,),
        )
        for record in _repository().searchable()
    ]
    candidates.extend(
        (
            SearchHit(
                "profile",
                item.item_id,
                item.title,
                item.organization or item.institution or item.type,
                "/profile",
                "confirmed" if item.confirmed_by_user else "pending",
            ),
            (item.description or "", item.evidence or "", item.domain or "", item.type),
        )
        for item in [*profile.items, *profile.constraints]
        if not item.sensitive
    )
    candidates.extend(
        (
            SearchHit(
                "application",
                record.id,
                record.job_title or "Candidatura",
                record.company,
                "/tracker",
            ),
            (" ".join(record.requirements),),
        )
        for record in JobTracker().list_analyses()
    )
    hits = rank(query, candidates, limit=40)
    return ok(
        [
            GlobalSearchResult(
                entity_type=hit.entity_type,
                entity_id=hit.entity_id,
                title=hit.title,
                subtitle=hit.subtitle,
                route=hit.route,
                review_status=hit.review_status,
            )
            for hit in hits
        ]
    )


def _proposal_transition(operation: Any) -> Any:
    try:
        return ok(operation())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Proposta não encontrada.") from exc
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


__all__ = ["router"]
