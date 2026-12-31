"""Local fallback extraction for universal profile items."""

from __future__ import annotations

import re
from collections.abc import Iterable
from functools import lru_cache

from modules.core.text_utils import counted, normalize_text, unique_texts
from modules.parsers.resume_parser import without_marker
from modules.profile.models import ProfileImportDraft, ProfileItem
from modules.profile.resume_items import Fact, read_resume

_NO_DOMAIN = "Geral"
_DOMAIN_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Saude", ("saude", "hospital", "clinica", "enfermagem", "coren", "crm", "crp", "uti")),
    ("Direito", ("direito", "juridico", "advogado", "oab", "peticao", "audiencia")),
    (
        "Engenharia",
        ("engenharia", "crea", "cft", "obra", "industrial", "nr10", "nr 10", "nr35", "nr 35"),
    ),
    ("Educacao", ("educacao", "professor", "licenciatura", "pedagogia", "escola", "aula")),
    ("Artes e Design", ("arte", "artes", "design", "portfolio", "ilustracao", "behance")),
    ("Pesquisa e Laboratorio", ("pesquisa", "lattes", "orcid", "laboratorio", "crq", "congresso")),
    (
        "Logistica e Transporte",
        (
            "logistica",
            "logistics",
            "estoque",
            "inventory",
            "armazem",
            "warehouse",
            "frete",
            "freight",
            "expedicao",
            "transportadora",
            "motorista",
            "entregas",
            "deliveries",
        ),
    ),
    ("Turismo e Servicos", ("turismo", "guia", "hotelaria", "idiomas", "recepcao")),
    ("Administracao e Operacoes", ("administracao", "financeiro", "compras", "atendimento")),
    ("Tecnologia e Dados", ("python", "sql", "software", "dados", "github", "api")),
)

_ITEM_RULES: tuple[tuple[str, tuple[str, ...], str], ...] = (
    (
        "education",
        ("ensino medio", "graduacao", "bacharel", "licenciatura", "faculdade"),
        "Formacao",
    ),
    ("technical_education", ("curso tecnico", "tecnico em", "tecnologo"), "Formacao tecnica"),
    ("postgraduate_education", ("pos-graduacao", "mba", "mestrado", "doutorado"), "Pos-graduacao"),
    ("language_course", ("ingles", "espanhol", "frances", "idioma"), "Idioma"),
    (
        "certification",
        ("certificacao", "certificado", "certificada", "certificado em"),
        "Certificacao",
    ),
    (
        "professional_registry",
        (
            "coren",
            "oab",
            "crm",
            "crp",
            "crea",
            "crq",
            "cft",
            "crc",
            "cau",
            "cref",
            "crf",
            "crmv",
            "cress",
            "crn",
            "cro",
        ),
        "Registro profissional",
    ),
    ("standard_or_norm", ("nr10", "nr 10", "nr35", "nr 35", "nr12", "nr 12"), "Norma ou NR"),
    ("research", ("iniciacao cientifica", "pesquisa", "lattes", "orcid"), "Pesquisa"),
    ("publication", ("publicacao", "artigo", "congresso", "anais"), "Publicacao"),
    ("portfolio", ("portfolio", "behance", "artstation", "instagram profissional"), "Portfolio"),
    ("project", ("projeto", "tcc", "extensao", "empresa junior"), "Projeto"),
    ("volunteer_work", ("voluntariado", "voluntario"), "Voluntariado"),
    ("freelance_work", ("freelancer", "autonomo"), "Trabalho autonomo"),
    ("internship", ("estagio", "estagiario"), "Estagio"),
    (
        "residency",
        ("residencia medica", "residencia multiprofissional", "residencia em", "internato"),
        "Residência ou internato",
    ),
    ("clinical_practice", ("clinica-escola", "atendimento clinico", "plantao"), "Pratica clinica"),
    ("teaching_practice", ("sala de aula", "monitoria", "docencia"), "Pratica docente"),
    (
        "laboratory_practice",
        ("laboratorio", "bancada", "analise quimica"),
        "Prática de laboratório",
    ),
    ("field_work", ("obra", "de campo", "levantamento"), "Trabalho de campo"),
    ("technical_skill", ("excel", "power bi", "python", "sql", "autocad"), "Competencia tecnica"),
    (
        "soft_skill",
        ("comunicacao", "lideranca", "organizacao", "atendimento"),
        "Competencia comportamental",
    ),
)


MAX_ITEMS = 300  # what a person can review, and what one confirmation accepts
_MAX_TEXT = 5_000  # of one item
# Types whose title says what the item is, with the line kept as its description.
_NAMED = frozenset({"professional_registry", "standard_or_norm", "language_course"})
# What a job usually mentions: with a period beside it, the line is the job.
_PART_OF_A_JOB = frozenset({"soft_skill", "technical_skill", "field_work"})
_PERIOD = re.compile(
    r"\b(?:19|20)\d{2}\s*(?:-|–|—|a|ate|to)\s*(?:\d{1,2}/|[a-z]{3,9}[ /.]{1,2}(?:de )?)?"
    r"(?:(?:19|20)\d{2}|atual|atualmente|presente|hoje|current|present|now)\b"
)


def extract_profile_items_local(
    text: str,
    *,
    source_type: str = "manual_notes",
    warnings: Iterable[str] = (),
) -> ProfileImportDraft:
    """Extract conservative profile item drafts from pasted text."""
    normalized = normalize_text(text)
    domains = _detect_domains(normalized)
    career_moments = _detect_career_moments(normalized)
    notes = [
        *warnings,
        "Extração local conservadora: revise antes de adicionar ao perfil.",
    ]
    if resume := read_resume(text):
        domains = sorted(domains, key=lambda domain: -_times_said(normalized, domain))
        items = [_item_of(fact, source_type=source_type, domains=domains) for fact in resume.facts]
        unread = [line for line in map(without_marker, resume.loose) if any(map(str.isalnum, line))]
        if resume.has_contact:
            notes.append("Seu nome e contato não viram fato: eles ficam em Identidade e objetivos.")
    else:
        items, unread = _items_from_text(text, source_type=source_type, domains=domains)
    if unread:
        notes.append(unread_warning(unread))
    if len(items) > MAX_ITEMS:
        notes.append(too_many_warning(len(items) - MAX_ITEMS))
    return ProfileImportDraft(
        items=items[:MAX_ITEMS],
        detected_domains=domains,
        career_moments=career_moments,
        warnings=notes,
        questions_to_confirm=[
            "Quais itens devem entrar como fatos confirmados?",
            "Algum registro, curso ou certificação precisa de evidência adicional?",
        ],
        provider_used="local",
        requested_provider="local",
        analysis_mode="local",
        needs_user_review=True,
    )


def unread_warning(lines: list[str]) -> str:
    """Names what did not become an item, so the person can add it by hand."""
    quoted = "; ".join(f"“{line if len(line) <= 80 else f'{line[:79]}…'}”" for line in lines[:5])
    return counted(
        f"{len(lines)} [trecho não virou|trechos não viraram] item: {quoted}. Se algum importar, adicione à mão no "
        "Perfil."
    )


def too_many_warning(left_out: int) -> str:
    return (
        f"O texto tem itens demais para uma revisão só: {left_out} ficaram de fora, a partir do "
        "fim. Importe essa parte em outra vez."
    )


def _items_from_text(
    original: str, *, source_type: str, domains: list[str]
) -> tuple[list[ProfileItem], list[str]]:
    """Every item each line states, and the lines that state none."""
    items: list[ProfileItem] = []
    unread: list[str] = []
    labels: set[str] = set()
    for statement in _statements(original):
        normalized = normalize_text(statement)
        listed = not statement.endswith((".", "!", "?"))
        types = _types_of(normalized, listed=listed)
        if not types:
            unread.append(statement)
            continue
        if len(statement) > _MAX_TEXT:
            unread.append(statement[_MAX_TEXT:])
        domain = _detect_domains(normalized)[0]
        domain = domains[0] if domain == _NO_DOMAIN else domain
        for item_type, label in types:
            title = _title_for_item(item_type, normalized, label)
            # A line of a list names one thing. A sentence is the proof of what the label says.
            named = item_type not in _NAMED and (listed or title in labels)
            labels.add(title)
            items.append(
                ProfileItem(
                    type=item_type,
                    title=_title_from(statement) if named else title,
                    description="" if named and len(statement) <= 240 else statement[:_MAX_TEXT],
                    area=domain,
                    domain=domain,
                    tags=_tags_for_text(normalized),
                    skills=_skills_for_text(normalized),
                    evidence=statement[:_MAX_TEXT],
                    source=source_type,
                    confidence="high"
                    if item_type in {"professional_registry", "standard_or_norm"}
                    else "medium",
                    confirmed_by_user=False,
                )
            )
    if not items and original.strip():
        shown = original.strip()
        items.append(
            ProfileItem(
                type="application_signal",
                title="Informação de perfil a revisar",
                description=shown[:_MAX_TEXT],
                area=domains[0],
                domain=domains[0],
                evidence=shown[:_MAX_TEXT],
                source=source_type,
                confidence="low",
                confirmed_by_user=False,
            )
        )
        unread = [shown[_MAX_TEXT:]] if len(shown) > _MAX_TEXT else []
    return _dedupe_items(items), unread


def _item_of(fact: Fact, *, source_type: str, domains: list[str]) -> ProfileItem:
    """A fact of a resume as an item to review, with a registration or a norm named as such."""
    said = normalize_text(f"{fact.title} {fact.evidence}")
    kind, title = fact.type, fact.title
    if kind in {"certification", "course", "skill"}:
        name = re.sub(r"\bnr-(?=\d)", "nr ", normalize_text(title))
        for named in ("professional_registry", "standard_or_norm"):
            if any(one == named for one, _ in _types_of(name, listed=True)):
                kind, title = named, _title_for_item(named, name, title)
    own = _detect_domains(said)[0]
    domain = domains[0] if own == _NO_DOMAIN else own
    studied = kind in {"education", "technical_education", "postgraduate_education"}
    return ProfileItem(
        type=kind,
        title=_title_from(title),
        description=fact.description[:_MAX_TEXT] or (None if title == fact.title else fact.title),
        # The area of a degree goes to the exported resume: only the person can say it.
        area=None if studied else domain,
        domain=domain,
        organization=fact.organization[:240] if fact.organization else None,
        institution=fact.institution[:240] if fact.institution else None,
        start_date=fact.start,
        end_date=fact.end,
        tags=_tags_for_text(said),
        skills=_skills_for_text(said),
        evidence=fact.evidence[:_MAX_TEXT],
        source=source_type,
        confidence="medium",
        confirmed_by_user=False,
    )


def _times_said(normalized: str, domain: str) -> int:
    words = dict(_DOMAIN_RULES).get(domain, ())
    return sum(len(_word(word).findall(normalized)) for word in words)


def _types_of(normalized: str, *, listed: bool) -> list[tuple[str, str]]:
    """The (type, label) of each rule the statement meets.

    A line of a list is one thing: besides a registration, a norm or a language, only the rule
    with the longest word counts, so "Pós-graduação em Saúde" is not a "graduação" too.
    """
    found: list[tuple[int, str, str]] = []
    for item_type, keywords, label in _ITEM_RULES:
        met = [len(keyword) for keyword in keywords if _says(normalized, keyword)]
        if met:
            found.append((max(met), item_type, label))
    if _PERIOD.search(normalized) and all(kind in _PART_OF_A_JOB for _, kind, _ in found):
        return [("experience", "Experiência")]
    if listed:
        others = [one for one in found if one[1] not in _NAMED]
        kept = max(others, key=lambda one: one[0]) if others else None
        found = [one for one in found if one[1] in _NAMED or one is kept]
    return [(item_type, label) for _, item_type, label in found]


@lru_cache(maxsize=512)
def _word(keyword: str) -> re.Pattern[str]:
    # A short word is itself, or its plural: "cro" is not in "Microsoft", nor "excel" in
    # "excelente". A longer one may go on: "hospital" is also in "hospitalar".
    end = r"s?\b" if len(keyword) <= 5 else ""
    return re.compile(rf"\b{re.escape(keyword)}{end}")


_CRM_OF_A_DOCTOR = re.compile(r"\bcrm\b\W{0,3}(?:[a-z]{2}\b\W{0,3})?\d|\bmedic[oa]s?\b")


def _says(normalized: str, keyword: str) -> bool:
    if keyword == "crm" and not _CRM_OF_A_DOCTOR.search(normalized):
        return False  # the sales software
    return bool(_word(keyword).search(normalized))


def _title_from(statement: str) -> str:
    return statement if len(statement) <= 240 else f"{statement[:239]}…"


def _detect_domains(normalized: str) -> list[str]:
    domains: list[str] = []
    for domain, keywords in _DOMAIN_RULES:
        if any(_says(normalized, keyword) for keyword in keywords):
            domains.append(domain)
    return domains or [_NO_DOMAIN]


def _detect_career_moments(normalized: str) -> list[str]:
    moments: list[str] = []
    for needle, label in {
        "estagio": "estagio",
        "estudante": "estudante",
        "recem formado": "recem_formado",
        "junior": "junior",
        "trainee": "trainee",
        "transicao": "transicao_de_carreira",
        "mestrado": "pos_graduacao",
        "doutorado": "pos_graduacao",
    }.items():
        if _says(normalized, needle):
            moments.append(label)
    return unique_texts(moments)


def _title_for_item(item_type: str, normalized: str, fallback: str) -> str:
    explicit = {
        "professional_registry": {
            "coren": "COREN",
            "oab": "OAB",
            "crm": "CRM",
            "crp": "CRP",
            "crea": "CREA",
            "crq": "CRQ",
            "cft": "CFT",
            "crc": "CRC",
            "cau": "CAU",
            "cref": "CREF",
            "crf": "CRF",
            "crmv": "CRMV",
            "cress": "CRESS",
            "crn": "CRN",
            "cro": "CRO",
        },
        "standard_or_norm": {
            "nr10": "NR10",
            "nr 10": "NR10",
            "nr35": "NR35",
            "nr 35": "NR35",
            "nr12": "NR12",
            "nr 12": "NR12",
        },
    }
    for needle, label in explicit.get(item_type, {}).items():
        if _says(normalized, needle):
            return label
    if item_type == "language_course":
        languages = [
            label
            for needle, label in {
                "ingles": "Inglês",
                "espanhol": "Espanhol",
                "frances": "Francês",
            }.items()
            if _says(normalized, needle)
        ]
        if languages:
            return ", ".join(languages)
    return fallback


def _tags_for_text(normalized: str) -> list[str]:
    tags = []
    for needle, label in {
        "lattes": "Lattes",
        "portfolio": "portfólio",
        "laboratorio": "laboratório",
        "atendimento": "atendimento",
        "obra": "obra",
        "hospital": "hospital",
        "escola": "escola",
        "turismo": "turismo",
    }.items():
        if _says(normalized, needle):
            tags.append(label)
    return unique_texts(tags)


def _skills_for_text(normalized: str) -> list[str]:
    skills = []
    for needle, label in {
        "excel": "Excel",
        "power bi": "Power BI",
        "python": "Python",
        "sql": "SQL",
        "autocad": "AutoCAD",
        "atendimento": "atendimento",
        "relatorio": "relatórios",
        "ingles": "Inglês",
        "espanhol": "Espanhol",
    }.items():
        if _says(normalized, needle):
            skills.append(label)
    return unique_texts(skills)


def _statements(text: str) -> list[str]:
    """One per line, and per sentence within it; the dot of "Node.js" ends neither."""
    parts = (part for line in text.splitlines() for part in re.split(r"(?<=[.!?;])\s+", line))
    cleaned = (without_marker(part).strip() for part in parts)
    return [part for part in cleaned if any(char.isalnum() for char in part)]


def _dedupe_items(items: list[ProfileItem]) -> list[ProfileItem]:
    """The same fact written twice is one item; two certifications are two."""
    unique: dict[tuple[str, str, str], ProfileItem] = {}
    for item in items:
        key = (item.type, normalize_text(item.title), normalize_text(item.evidence or ""))
        unique.setdefault(key, item)
    return list(unique.values())
