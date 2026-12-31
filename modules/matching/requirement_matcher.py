"""Requirement normalization and matching for Match Engine 2."""

from __future__ import annotations

import re
from dataclasses import dataclass

from modules.ai.schemas.job_extraction import JobExtractionOutput, JobRequirement
from modules.core.terms import terms_overlap
from modules.core.text_utils import normalize_text
from modules.domain_intelligence.aliases import AliasEntry, normalize_alias
from modules.matching.claims import is_strict_code, read_claims
from modules.matching.models import (
    CandidateEvidence,
    EvidenceSource,
    GapSeverity,
    MatchRequirement,
    MatchStatus,
    RequirementCategory,
    RequirementCriticality,
    RequirementImportance,
    RequirementMatch,
)
from modules.matching.statement_evidence import (
    A_CATCH,
    assess_statement,
    is_qualified,
    meaningful_words,
    only_not_affirmed,
    only_with_a_catch,
)


@dataclass(frozen=True)
class ProfessionalCredential:
    """Known professional license or registration signal."""

    code: str
    label: str
    category: RequirementCategory
    domain: str


PROFESSIONAL_CREDENTIALS: dict[str, ProfessionalCredential] = {
    "crm": ProfessionalCredential(
        "CRM", "Conselho Regional de Medicina", "professional_license", "healthcare"
    ),
    "cro": ProfessionalCredential(
        "CRO", "Conselho Regional de Odontologia", "professional_license", "healthcare"
    ),
    "crf": ProfessionalCredential(
        "CRF", "Conselho Regional de Farmácia", "professional_license", "healthcare"
    ),
    "coren": ProfessionalCredential(
        "COREN", "Conselho Regional de Enfermagem", "professional_license", "nursing"
    ),
    "crefito": ProfessionalCredential(
        "CREFITO",
        "Conselho Regional de Fisioterapia e Terapia Ocupacional",
        "professional_license",
        "healthcare",
    ),
    "crn": ProfessionalCredential(
        "CRN", "Conselho Regional de Nutrição", "professional_license", "healthcare"
    ),
    "crmv": ProfessionalCredential(
        "CRMV", "Conselho Regional de Medicina Veterinária", "professional_license", "healthcare"
    ),
    "crp": ProfessionalCredential(
        "CRP", "Conselho Regional de Psicologia", "professional_license", "psychology"
    ),
    "cref": ProfessionalCredential(
        "CREF", "Conselho Regional de Educação Física", "professional_license", "education"
    ),
    "crtr": ProfessionalCredential(
        "CRTR", "Conselho Regional de Técnicos em Radiologia", "professional_license", "healthcare"
    ),
    "crea": ProfessionalCredential(
        "CREA", "Conselho Regional de Engenharia e Agronomia", "professional_license", "engineering"
    ),
    "cau": ProfessionalCredential(
        "CAU", "Conselho de Arquitetura e Urbanismo", "professional_license", "architecture"
    ),
    "cft": ProfessionalCredential(
        "CFT",
        "Conselho Federal dos Tecnicos Industriais",
        "professional_license",
        "technical_course",
    ),
    "crt": ProfessionalCredential(
        "CRT",
        "Conselho Regional dos Tecnicos Industriais",
        "professional_license",
        "technical_course",
    ),
    "crq": ProfessionalCredential(
        "CRQ", "Conselho Regional de Química", "professional_license", "industrial"
    ),
    "oab": ProfessionalCredential(
        "OAB", "Ordem dos Advogados do Brasil", "professional_license", "business"
    ),
    "crc": ProfessionalCredential(
        "CRC", "Conselho Regional de Contabilidade", "professional_license", "finance"
    ),
    "cra": ProfessionalCredential(
        "CRA", "Conselho Regional de Administração", "professional_license", "business"
    ),
    "corecon": ProfessionalCredential(
        "CORECON", "Conselho Regional de Economia", "professional_license", "finance"
    ),
    "crb": ProfessionalCredential(
        "CRB", "Conselho Regional de Biblioteconomia", "professional_license", "education"
    ),
    "cress": ProfessionalCredential(
        "CRESS", "Conselho Regional de Serviço Social", "professional_license", "social_services"
    ),
    "conrerp": ProfessionalCredential(
        "CONRERP", "Conselho Regional de Relações Públicas", "professional_license", "communication"
    ),
    "creci": ProfessionalCredential(
        "CRECI", "Conselho Regional de Corretores de Imóveis", "professional_license", "business"
    ),
    "crbio": ProfessionalCredential(
        "CRBio", "Conselho Regional de Biologia", "professional_license", "healthcare"
    ),
    "mte": ProfessionalCredential(
        "MTE", "Registro profissional MTE", "professional_registration", "general"
    ),
    "drt": ProfessionalCredential(
        "DRT", "Registro profissional DRT", "professional_registration", "general"
    ),
}

_STATUS_RANK: dict[MatchStatus, int] = {
    "not_applicable": 0,
    "unknown": 0,
    "missing": 0,
    "partial": 1,
    "met": 2,
}
REQUIRED_TERMS = {
    "obrigatorio",
    "obrigatoria",
    "necessario",
    "necessaria",
    "exige",
    "requer",
    "mandatorio",
}
PREFERRED_TERMS = {"desejavel", "diferencial", "preferencial", "plus", "seria um diferencial"}
OPTIONAL_TERMS = {"opcional", "nice to have"}


def classify_professional_credential(term: str) -> ProfessionalCredential | None:
    """Return a known professional credential by acronym."""
    return PROFESSIONAL_CREDENTIALS.get(normalize_text(term))


def detect_professional_credentials(text: str) -> list[ProfessionalCredential]:
    """Detect professional license/registration acronyms in text."""
    normalized = normalize_text(text)
    detected: list[ProfessionalCredential] = []
    for key, credential in PROFESSIONAL_CREDENTIALS.items():
        if re.search(rf"(?<!\w){re.escape(key)}(?!\w)", normalized):
            detected.append(credential)
    return detected


def normalize_requirement(
    requirement_text: str,
    *,
    category: RequirementCategory | str = "other",
    importance: RequirementImportance | str = "unclear",
    criticality: str = "medium",
    domain: str = "",
    evidence: str = "",
    confidence: float = 0.7,
) -> MatchRequirement:
    """Normalize one job requirement with aliases and professional credential rules."""
    text = requirement_text.strip()
    alias = normalize_alias(text)
    credential = _first_credential(text)
    normalized_name = credential.code if credential else _alias_name(alias, text)
    inferred_importance = _infer_importance(text, str(importance))
    inferred_category = _infer_category(text, str(category), alias, credential)
    inferred_criticality = _infer_criticality(str(criticality), inferred_importance, credential)
    return MatchRequirement(
        requirement_text=text,
        normalized_name=normalized_name,
        category=inferred_category,
        importance=inferred_importance,
        criticality=inferred_criticality,
        domain=credential.domain if credential else domain or (alias.domain if alias else ""),
        evidence=evidence or text,
        confidence=confidence,
    )


def requirements_from_job_extraction(job: JobExtractionOutput) -> list[MatchRequirement]:
    """Build Match Engine requirements from v0.10 structured job extraction."""
    requirements: list[MatchRequirement] = []
    for item in [
        *job.requirements,
        *job.tools,
        *job.softwares,
        *job.equipment,
        *job.education_requirements,
    ]:
        requirements.append(_from_job_requirement(item))
    for credential in [*job.certifications, *job.professional_licenses]:
        requirements.append(
            normalize_requirement(
                credential.name,
                category=credential.type if credential.type != "course" else "certification",
                importance="required",
                criticality="knockout" if credential.type == "professional_license" else "high",
                evidence="; ".join(credential.evidence),
                confidence=credential.confidence,
            )
        )
    return _dedupe_requirements(requirements)


def match_requirements(
    requirements: list[MatchRequirement],
    evidence: list[CandidateEvidence],
    lines: dict[EvidenceSource, list[str]] | None = None,
) -> list[RequirementMatch]:
    """Match each requirement against candidate evidence and, when given, its source lines."""
    known = lines or {}
    claimed = [
        item
        for item in evidence
        if not only_not_affirmed(item.skill, known.get(item.evidence_source, []))
    ]
    return [
        _match_lines(match_requirement(requirement, claimed), known) for requirement in requirements
    ]


def _match_lines(
    match: RequirementMatch, lines: dict[EvidenceSource, list[str]]
) -> RequirementMatch:
    """Let the person's own sentences prove, qualify or deny what the known names say."""
    requirement = match.requirement
    if match.match_status == "met" and is_qualified(requirement.requirement_text):
        # The name alone does not say the level, the number or the period that is asked.
        named = match.candidate_evidence
        lines = {**{item.evidence_source: [item.evidence_text] for item in named}, **lines}
        strict = any(
            is_strict_code(word) for word in meaningful_words(requirement.requirement_text)
        )
        match = (
            _missing(requirement)
            if strict
            else _partial(
                requirement,
                named,
                note="O tema aparece, mas não o nível, o número ou o tempo pedido. Confira.",
            )
        )
    elif match.match_status == "met" and all(
        only_with_a_catch(item.skill, lines.get(item.evidence_source, []))
        for item in match.candidate_evidence
    ):
        match = _partial(requirement, match.candidate_evidence, note=A_CATCH)
    for source, texts in lines.items():
        found = assess_statement(requirement.requirement_text, texts)
        if found.status == "not_applicable":
            return match.model_copy(
                update={
                    "match_status": "not_applicable",
                    "candidate_evidence": [],
                    "evidence_source": "none",
                    "gap_severity": "none",
                    "safe_action": "",
                    "note": found.reason,
                }
            )
        from_lines_only = all(item.evidence_source == source for item in match.candidate_evidence)
        if found.denied and from_lines_only:
            denied = _missing(requirement, note=found.reason)
            return denied.model_copy(update={"basis": "denied"})
        better = _STATUS_RANK[found.status] > _STATUS_RANK[match.match_status]
        # A name found by the extractor says less than the sentence it came from.
        qualified = found.status == "partial" and bool(found.reason) and from_lines_only
        if better or qualified or found.status == match.match_status == "partial":
            proven = found.status == "met"
            match = RequirementMatch(
                requirement=requirement,
                match_status=found.status,
                candidate_evidence=[
                    CandidateEvidence(
                        skill=found.evidence[:160],
                        normalized_name=requirement.normalized_name,
                        category=requirement.category,
                        evidence_source=source,
                        evidence_text=found.evidence,
                        strength="medium" if proven else "weak",
                        confidence=0.75 if proven else 0.5,
                    )
                ],
                evidence_source=source,
                confidence=0.75 if proven else 0.5,
                gap_severity="none"
                if proven
                else "medium"
                if requirement.importance == "required"
                else "low",
                safe_action="Manter essa evidência visível e conectada à vaga."
                if proven
                else "Descrever a experiência relacionada sem afirmar domínio direto sem evidência.",
                note=found.reason or _not_seen(requirement.requirement_text, found.missing),
            )
        elif found.status == match.match_status == "missing" and found.reason and not match.note:
            match = match.model_copy(update={"note": found.reason})
        elif found.status == "unknown" and match.match_status == "missing":
            match = match.model_copy(
                update={"match_status": "unknown", "gap_severity": "none", "note": found.reason}
            )
    return match


def _not_seen(statement: str, words: tuple[str, ...]) -> str:
    """Name the absent words as the ad wrote them, accents included."""
    parts = re.findall(r"[A-Za-z]{2,8}[ -]\d+|\S+", statement)
    written = [word.strip(".,;:()") for word in parts if set(meaningful_words(word)) & set(words)]
    return f"Não encontrei: {', '.join(written or words)}." if words else ""


def match_requirement(
    requirement: MatchRequirement,
    evidence: list[CandidateEvidence],
) -> RequirementMatch:
    """Compare one requirement against normalized candidate evidence."""
    matching = [_evidence for _evidence in evidence if _matches(requirement, _evidence)]
    if matching:
        confidence = min(0.98, max(item.confidence for item in matching) + 0.05)
        return RequirementMatch(
            requirement=requirement,
            match_status="met",
            candidate_evidence=matching,
            evidence_source=matching[0].evidence_source,
            confidence=confidence,
            gap_severity="none",
            safe_action="Manter essa evidência visível e conectada à vaga.",
        )

    partial = [_evidence for _evidence in evidence if _partial_matches(requirement, _evidence)]
    if partial:
        return _partial(requirement, partial)

    if requirement.confidence < 0.55 or requirement.importance == "unclear":
        return RequirementMatch(
            requirement=requirement,
            match_status="unknown",
            candidate_evidence=[],
            evidence_source="none",
            confidence=min(0.5, max(0.1, requirement.confidence)),
            gap_severity="none",
            safe_action="Confirmar o requisito e buscar evidência antes de concluir o fit.",
        )
    return _missing(requirement)


def _partial(
    requirement: MatchRequirement, evidence: list[CandidateEvidence], *, note: str = ""
) -> RequirementMatch:
    return RequirementMatch(
        requirement=requirement,
        match_status="partial",
        candidate_evidence=evidence,
        evidence_source=evidence[0].evidence_source,
        confidence=max(0.35, min(0.75, max(item.confidence for item in evidence))),
        gap_severity="medium" if requirement.importance == "required" else "low",
        safe_action="Descrever a experiência relacionada sem afirmar domínio direto sem evidência.",
        note=note,
    )


def _missing(requirement: MatchRequirement, *, note: str = "") -> RequirementMatch:
    severity = _missing_gap_severity(requirement)
    return RequirementMatch(
        requirement=requirement,
        match_status="missing",
        candidate_evidence=[],
        evidence_source="none",
        confidence=max(0.2, requirement.confidence),
        gap_severity=severity,
        safe_action=_missing_safe_action(requirement, severity),
        note=note,
    )


def evidence_from_text(
    text: str,
    *,
    source: str = "resume",
    category: RequirementCategory = "other",
    confidence: float = 0.65,
) -> list[CandidateEvidence]:
    """Create candidate evidence from plain text and known aliases."""
    evidence: list[CandidateEvidence] = []
    claims = [read_claims(line) for line in text.splitlines() if line.strip()]
    if any(item.standing != "affirmed" for claim in claims for item in claim.segments):
        text = " , ".join(claim.affirmed for claim in claims if claim.affirmed)
    for credential in detect_professional_credentials(text):
        evidence.append(
            CandidateEvidence(
                skill=credential.code,
                normalized_name=credential.code,
                category=credential.category,
                evidence_source=source,  # type: ignore[arg-type]
                evidence_text=credential.label,
                strength="strong",
                confidence=0.9,
            )
        )
    alias = normalize_alias(text)
    if alias:
        evidence.append(
            CandidateEvidence(
                skill=alias.normalized_name,
                normalized_name=alias.normalized_name,
                category=alias.category,  # type: ignore[arg-type]
                evidence_source=source,  # type: ignore[arg-type]
                evidence_text=text,
                strength="medium",
                confidence=alias.confidence,
            )
        )
    if not evidence and text.strip():
        evidence.append(
            CandidateEvidence(
                skill=text.strip(),
                normalized_name=_normalize_name(text),
                category=category,
                evidence_source=source,  # type: ignore[arg-type]
                evidence_text=text.strip(),
                strength="weak",
                confidence=confidence,
            )
        )
    return evidence


def _from_job_requirement(item: JobRequirement) -> MatchRequirement:
    return normalize_requirement(
        item.normalized_name or item.text,
        category=item.category,
        importance=item.importance,
        criticality=item.criticality,
        domain=item.domain,
        evidence=item.evidence,
        confidence=item.confidence,
    )


def _first_credential(text: str) -> ProfessionalCredential | None:
    credentials = detect_professional_credentials(text)
    return credentials[0] if credentials else None


def _alias_name(alias: AliasEntry | None, text: str) -> str:
    return alias.normalized_name if alias else _normalize_name(text)


def _normalize_name(text: str) -> str:
    return normalize_text(text).replace(" ", "_")


def _infer_importance(text: str, explicit: str) -> RequirementImportance:
    if explicit in {"required", "preferred", "optional", "unclear"} and explicit != "unclear":
        return explicit  # type: ignore[return-value]
    normalized = normalize_text(text)
    if any(term in normalized for term in REQUIRED_TERMS):
        return "required"
    if any(term in normalized for term in PREFERRED_TERMS):
        return "preferred"
    if any(term in normalized for term in OPTIONAL_TERMS):
        return "optional"
    return "unclear" if explicit == "unclear" else "required"


def _infer_category(
    text: str,
    explicit: str,
    alias: AliasEntry | None,
    credential: ProfessionalCredential | None,
) -> RequirementCategory:
    if credential:
        return credential.category
    if explicit in RequirementCategory.__args__ and explicit != "other":  # type: ignore[attr-defined]
        return explicit  # type: ignore[return-value]
    if alias and alias.category in RequirementCategory.__args__:  # type: ignore[attr-defined]
        return alias.category  # type: ignore[return-value]
    if explicit == "other":
        return "other"
    normalized = normalize_text(text)
    if any(term in normalized for term in ("bacharel", "graduacao", "superior", "tecnico em")):
        return "education"
    if any(term in normalized for term in ("anos", "experiencia")):
        return "experience"
    return "other"


def _infer_criticality(
    explicit: str,
    importance: RequirementImportance,
    credential: ProfessionalCredential | None,
) -> RequirementCriticality:
    if explicit in {"low", "medium", "high", "knockout"} and explicit != "medium":
        return explicit  # type: ignore[return-value]
    if credential and importance == "required":
        return "knockout"
    if credential and importance == "preferred":
        return "medium"
    return "high" if importance == "required" else "medium"


def _matches(requirement: MatchRequirement, evidence: CandidateEvidence) -> bool:
    return (
        requirement.normalized_name.casefold() == evidence.normalized_name.casefold()
        or requirement.normalized_name.casefold() == evidence.skill.casefold()
    )


def _partial_matches(requirement: MatchRequirement, evidence: CandidateEvidence) -> bool:
    req = requirement.normalized_name.casefold().replace("_", " ")
    ev = evidence.normalized_name.casefold().replace("_", " ")
    return requirement.category == evidence.category and terms_overlap(req, ev)


def _missing_gap_severity(requirement: MatchRequirement) -> GapSeverity:
    if requirement.criticality == "knockout":
        return "knockout"
    if requirement.importance == "required":
        return "high"
    if requirement.importance == "preferred":
        return "medium"
    if requirement.importance == "optional":
        return "low"
    return "medium"


def _missing_safe_action(requirement: MatchRequirement, severity: GapSeverity) -> str:
    if requirement.category in {"professional_license", "professional_registration"}:
        return (
            f"A vaga exige {requirement.normalized_name}. Como não há evidência no currículo, "
            f"trate como gap {severity}. Se você possui esse registro ativo, torne essa informação "
            "visível; caso contrário, a vaga pode não ser compatível."
        )
    if severity == "knockout":
        return "Não afirmar esse requisito sem evidência; buscar vaga compatível ou obter a credencial real."
    return "Se for verdadeiro, tornar essa evidência mais clara no currículo."


def _dedupe_requirements(requirements: list[MatchRequirement]) -> list[MatchRequirement]:
    deduped: dict[tuple[str, str], MatchRequirement] = {}
    for requirement in requirements:
        key = (requirement.normalized_name.casefold(), requirement.category)
        deduped.setdefault(key, requirement)
    return list(deduped.values())
