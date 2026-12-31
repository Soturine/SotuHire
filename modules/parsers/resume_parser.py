"""Resume text and file parser with lightweight PDF/DOCX support."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from modules.core.text_utils import extract_keywords, normalize_text, unique_texts
from modules.parsers.job_description_parser import CITY_PATTERN, SKILL_CATALOG
from modules.schemas.resume_profile import ResumeProfileSchema

# "2019-2021" has the digits of a phone, but it is when a job happened.
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?55\s*)?(?:\(?\d{2}\)?\s*)?"
    r"(?!(?:19|20)\d{2}[-\s]?(?:19|20)\d{2}(?!\d))\d{4,5}[-\s]?\d{4}(?!\d)"
    r"|(?<!\d)(?:\+?1[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}(?!\d)"  # (512) 555-0100
    r"|\+(?!55)\d(?:[\s().-]{0,2}\d){7,13}(?!\d)"  # any other country: +44 20 7946 0958
)
PERIOD_PATTERN = re.compile(
    r"\b(?:jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-zç]*/?\s*\d{2,4}"
    r"|\b(?:19|20)\d{2}\s*(?:-|–|—|a|até)\s*(?:(?:19|20)\d{2}|atual|presente)"
    r"|\b(?:19|20)\d{2}\b",
    flags=re.IGNORECASE,
)
SKILL_CATEGORY_PREFIX_PATTERN = re.compile(
    r"^\s*(?:"
    r"linguagens?|web(?:\s*/\s*mobile)?|mobile|dados(?:\s*/\s*devops\s*/\s*ferramentas)?|"
    r"devops|bancos?\s+de\s+dados?|hardware(?:\s*/\s*iot)?|iot|ferramentas?|tecnologias?|"
    r"stack|compet[eê]ncias(?:\s+t[eé]cnicas)?|frameworks?"
    r")\s*:\s*",
    flags=re.IGNORECASE,
)


@dataclass
class ResumeSection:
    """A heading and all resume lines that belong to it."""

    name: str
    title: str
    lines: list[str]
    origins: list[int] = field(default_factory=list)  # index of each line in the parsed input


SECTION_ALIASES = {
    "summary": {
        "objetivo",
        "objetivo profissional",
        "perfil",
        "perfil profissional",
        "resumo",
        "resumo profissional",
        "summary",
        "professional summary",
        "about me",
        "sobre",
        "sobre mim",
        "profile",
    },
    "education": {
        "academic",
        "academic background",
        "educacao",
        "education",
        "formacao",
        "formacao academica",
        "formacao profissional",
        "formacao e cursos",
        "formacao academica e cursos",
    },
    "experiences": {
        "atuacao profissional",
        "employment",
        "employment history",
        "experience",
        "professional experience",
        "experiencia",
        "experiencia profissional",
        "experiencia profissional e tecnica",
        "experiencia tecnica",
        "experiencias",
        "experiencias profissionais",
        "historico profissional",
        "work experience",
    },
    "projects": {
        "portfolio",
        "projetos",
        "projetos academicos",
        "projetos destacados",
        "projetos pessoais",
        "projetos profissionais",
        "projetos relevantes",
        "projetos selecionados",
        "projects",
    },
    "courses": {"cursos", "cursos complementares", "cursos livres", "formacao complementar"},
    "certifications": {
        "certificacoes",
        "certificacoes e registros",
        "certificados",
        "certifications",
        "licenses and certifications",
        "registro profissional",
    },
    "skills": {
        "competencias",
        "competencias tecnicas",
        "habilidades",
        "skills",
        "technical skills",
        "skills tecnicas",
        "stack",
        "stack tecnica",
        "tecnologias",
    },
    "soft_skills": {
        "competencias comportamentais",
        "habilidades comportamentais",
        "habilidades interpessoais",
        "interpersonal skills",
        "soft skills",
        "softskills",
    },
    "languages": {"idiomas", "languages"},
    "links": {"links", "redes", "redes sociais"},
    "contact": {"contato", "contatos", "dados pessoais", "contact", "contact information"},
    "publications": {"publicacoes", "producao academica", "producao cientifica", "publications"},
    "awards": {"premios", "premiacoes", "awards", "honors and awards"},
    "volunteer": {"voluntariado", "trabalho voluntario", "volunteering", "volunteer experience"},
    "interests": {"hobbies", "interesses", "interests"},
    "references": {"referencias", "references"},
}
# People name sections in many ways, always with the same few words: "Trajetória Profissional",
# "Cursos e Certificações", "Core Competencies". A line made only of them is a heading, and its
# first noun says of which section.
_HEADING_NOUNS = {
    word: section
    for section, words in {
        "summary": "apresentacao objective objetivo perfil profile qualificacoes qualifications "
        "resumo summary",
        "experiences": "background career carreira employment experience experiencia experiencias "
        "historico history trajetoria",
        "education": "educacao education escolaridade formacao",
        "projects": "projects projetos",
        "courses": "courses cursos",
        "certifications": "certificacoes certificados certificates certifications licencas licenses",
        "skills": "competencias competencies conhecimentos expertise habilidades skills",
        "languages": "idiomas languages linguas",
        "publications": "publicacoes publications",
        "awards": "awards honors premiacoes premios",
        "volunteer": "voluntariado volunteering",
        "interests": "hobbies interesses interests",
        "references": "referencias references",
    }.items()
    for word in words.split()
}
_HEADING_LINKS = frozenset(
    ["a", "and", "as", "da", "das", "de", "do", "dos", "e", "em", "in", "o", "of", "the"]
)
_HEADING_QUALIFIERS = frozenset(
    [
        "academic",
        "academica",
        "academicas",
        "academico",
        "academicos",
        "additional",
        "areas",
        "chave",
        "complementar",
        "complementares",
        "core",
        "extracurriculares",
        "ferramentas",
        "gerais",
        "informatica",
        "key",
        "main",
        "other",
        "outras",
        "outros",
        "pessoais",
        "personal",
        "principais",
        "professional",
        "profissionais",
        "profissional",
        "registros",
        "relevant",
        "relevantes",
        "selected",
        "tecnicas",
        "tecnicos",
        "technical",
        "tecnologias",
        "tools",
        "training",
        "treinamentos",
        "work",
    ]
)
_MAX_HEADING_WORDS = 6
ROLE_TERMS = {
    "analista",
    "assistant",
    "assistente",
    "bolsista",
    "developer",
    "desenvolvedor",
    "eletricista",
    "engenheiro",
    "estagio",
    "estagiario",
    "freelancer",
    "monitor",
    "suporte",
    "tecnico",
}
PROJECT_TERMS = {
    "aplicacao",
    "app",
    "dashboard",
    "plataforma",
    "projeto academico",
    "projeto pessoal",
    "projeto profissional",
    "sistema",
}
PROJECT_DETAIL_LABELS = {
    "atividades",
    "contexto",
    "descricao",
    "destaques",
    "ferramentas",
    "impacto",
    "responsabilidades",
    "resultados",
    "stack",
    "tecnologias",
}
EDUCATION_TERMS = {
    "bacharelado",
    "curso tecnico",
    "engenharia",
    "faculdade",
    "graduacao",
    "tecnologia em",
    "tecnico em",
    "universidade",
}
COURSE_TERMS = {"certificacao", "certificado", "curso", "formacao complementar", "treinamento"}
SOFT_SKILL_CATALOG = [
    "Adaptabilidade",
    "Aprendizado contínuo",
    "Aprendizado rápido",
    "Autonomia",
    "Comunicação",
    "Comunicação técnica",
    "Criatividade",
    "Liderança",
    "Melhoria contínua",
    "Organização",
    "Proatividade",
    "Resolução de problemas",
    "Trabalho em equipe",
]
LANGUAGE_CATALOG = ["Português", "Inglês", "Espanhol", "Francês", "Alemão", "Italiano"]
SKILL_CATEGORY_NAMES = {
    "banco de dados",
    "bancos de dados",
    "competencias",
    "competencias tecnicas",
    "dados",
    "devops",
    "ferramentas",
    "frameworks",
    "hardware",
    "iot",
    "linguagem",
    "linguagens",
    "mobile",
    "stack",
    "tecnologias",
    "web",
}


def _unique(items: list[str]) -> list[str]:
    return unique_texts(item.strip(" \t-*•|") for item in items)


def _section_marker(line: str) -> tuple[str | None, str, str]:
    """Return section name, original heading, and optional inline content."""
    stripped = line.strip(" \t#-*•")
    if section := _heading_section(stripped.rstrip(":")):
        return section, stripped.rstrip(":"), ""
    if separator := re.search(r"[:|]|\s-|-\s", stripped):
        title = stripped[: separator.start()].strip()
        trailing = stripped[separator.end() :].strip()
        if trailing and (section := _heading_section(title)):
            return section, title, trailing
    return None, "", ""


def _heading_section(text: str) -> str | None:
    """The section a heading opens; ``None`` when the text says anything a heading would not."""
    words = re.sub(r"[&/,]", " e ", text).split()
    if not 0 < len(words) <= 2 * _MAX_HEADING_WORDS:
        return None
    normalized = normalize_text(text)
    for section, aliases in SECTION_ALIASES.items():
        if normalized in aliases:
            return section
    said = [word for word in normalize_text(" ".join(words)).split() if word not in _HEADING_LINKS]
    if len(said) > _MAX_HEADING_WORDS or normalize_text(words[-1]) in _HEADING_LINKS:
        return None
    if not all(word in _HEADING_NOUNS or word in _HEADING_QUALIFIERS for word in said):
        return None
    return next((_HEADING_NOUNS[word] for word in said if word in _HEADING_NOUNS), None)


def detected_sections(text: str) -> set[str]:
    """Return the sections introduced by a real heading, not by a word inside a paragraph."""
    found = (_section_marker(line.strip())[0] for line in text.splitlines() if line.strip())
    return {section for section in found if section}


def split_entries(section: ResumeSection) -> list[list[int]]:
    """Positions, within ``section.lines``, of each item a person would review separately."""
    starts_entry = {
        "experiences": _starts_experience,
        "projects": _starts_project,
        "education": _starts_education,
        "courses": _starts_course,
        "certifications": _starts_course,
    }.get(section.name)
    entries: list[list[int]] = []
    first = next((line for line in section.lines if line.strip()), "")
    # When the section opens with "Cargo — Empresa | 2021 - 2024", every job is written that way
    # and the line above the next one is the last thing done in the previous job. When it opens
    # with the company and the role on lines of their own, the next jobs do too.
    titles = _titles_above_the_first_period(section.lines)
    whole_line = _names_role_and_place(first)
    for position, line in enumerate(section.lines):
        if not line.strip():
            continue
        # "• Projeto de 03/2022 a 06/2022" is something done in the job, not the next job.
        duty = bool(_MARKED.match(line.lstrip())) and not _MARKED.match(first.lstrip())
        dated = section.name == "experiences" and names_a_period(line) and not duty
        if not entries or dated or (starts_entry is not None and starts_entry(line)):
            entries.append([])
            # "Analista de Qualidade" on the line above "Aurora, 2021 - 2024" is the same job.
            above_it = titles or int(whole_line and not _names_role_and_place(line))
            while dated and above_it and len(entries) > 1:
                if not _reads_as_a_title(section.lines[entries[-2][-1]]):
                    break
                entries[-1].insert(0, entries[-2].pop())
                above_it -= 1
                if not entries[-2]:
                    del entries[-2]
        entries[-1].append(position)
    return entries


_MARKED = re.compile(r"[•*·●▪◦➢✓–—-]\s")
# A dash or an asterisk is a marker only when a space follows: "-30% de perdas" is a result.
_MARKER = re.compile(r"[•●▪◦➢✓]\s*|[*·–—-]\s+")


def without_marker(line: str) -> str:
    """The line without the bullet that opens it."""
    line = line.strip()
    marker = _MARKER.match(line)
    return line[marker.end() :] if marker else line


def _titles_above_the_first_period(lines: list[str]) -> int:
    """How many lines (company, role) this person writes above the period of a job: 0 to 2."""
    written = [line for line in lines if line.strip()]
    first = next((index for index, line in enumerate(written) if names_a_period(line)), 0)
    if not first:
        return 0
    return 2 if first > 1 and all(map(_reads_as_a_title, written[first - 2 : first])) else 1


def _reads_as_a_title(line: str) -> bool:
    line = line.strip()
    return (
        len(line) <= 60
        and line[0].isalnum()
        and line[-1] not in ".;:,"
        and not names_a_period(line)
    )


def names_a_period(line: str) -> bool:
    return len(line) <= 120 and bool(PERIOD_PATTERN.search(normalize_text(line)))


_CONTACT_WORDS = 8  # "Enfermeira intensivista, COREN-SP 123456" opens a resume; a sentence does not


def split_header(lines: list[str]) -> tuple[list[str], list[str]]:
    """The name and contact that open a resume, and what was written before the first heading."""
    contact: list[str] = []
    rest: list[str] = []
    for line in lines:
        reach = _detect_email(line) or _detect_links(line) or PHONE_PATTERN.search(line)
        place = CITY_PATTERN.search(line) and not line.endswith(".")
        prose = len(line.split()) > _CONTACT_WORDS and not place
        if reach or not (rest or prose or names_a_period(line)):
            contact.append(line)
        else:
            rest.append(line)
    return contact, rest


def _names_role_and_place(line: str) -> bool:
    """ "Recepcionista — Beta | 2018 - 2020" says both; "Clínica Beta, 2018 - 2020" only one."""
    said = PERIOD_PATTERN.sub(" ", normalize_text(line))
    return (
        len(
            [
                p
                for p in re.split(r"\s[—–-]\s|[|,]|\s(?:na|no|at)\s", said)
                if re.search(r"[a-z]{2}", p)
            ]
        )
        > 1
    )


def split_sections(lines: list[str]) -> list[ResumeSection]:
    """Every input line lands in exactly one section, in order; headings become titles."""
    sections = [ResumeSection(name="header", title="", lines=[])]
    markers = [_section_marker(line) for line in lines]
    jobs_below = _jobs_below(lines, markers)
    opened_marked = opened_inline = False
    for index, line in enumerate(lines):
        detected, title, trailing = markers[index]
        marked = _is_marked(line)
        if detected and sections[-1].name in {"experiences", "projects"}:
            # A heading is written like the one that opened the section. "• Idiomas: aulas de
            # inglês" under a plain "Experiência", or "Projetos: ..." with another job below it,
            # is something done in the job.
            shape = _job_shape(sections[-1].lines)
            if (
                (marked and not opened_marked)
                or (trailing and normalize_text(title) in PROJECT_DETAIL_LABELS)
                or (trailing and not opened_inline and shape in jobs_below[index])
            ):
                detected = None
        if detected:
            opened_marked, opened_inline = marked, bool(trailing)
            sections.append(ResumeSection(name=detected, title=title, lines=[]))
            if trailing:
                sections[-1].lines.append(trailing)
                sections[-1].origins.append(index)
            continue
        sections[-1].lines.append(line)
        sections[-1].origins.append(index)
    return sections


def _is_marked(line: str) -> bool:
    """Opened by a bullet, and not decorated on both sides ("--- Experiência ---")."""
    line = line.strip()
    return bool(_MARKED.match(line)) and line[-1] not in "*-–—•"


def _job_shape(lines: list[str]) -> bool | None:
    """How the first job of the section says its period: with role and place, or without them."""
    first = next((line for line in lines if not _is_marked(line) and names_a_period(line)), None)
    return None if first is None else _names_role_and_place(first)


def _jobs_below(
    lines: list[str], markers: list[tuple[str | None, str, str]]
) -> list[frozenset[bool | None]]:
    """For each line, the shapes of the jobs written after it and before the next plain heading."""
    below: list[frozenset[bool | None]] = []
    shapes: frozenset[bool | None] = frozenset()
    for line, (detected, _title, trailing) in zip(reversed(lines), reversed(markers), strict=True):
        below.append(shapes)
        if detected and not trailing and not _is_marked(line):
            shapes = frozenset()
        elif not detected and not _is_marked(line) and names_a_period(line):
            shapes |= {_names_role_and_place(line)}
    below.reverse()
    return below


def _section_lines(sections: list[ResumeSection], name: str) -> list[str]:
    return [line for section in sections if section.name == name for line in section.lines]


def _detect_name(lines: list[str]) -> str:
    for line in lines[:6]:
        candidate = line.strip()
        normalized = normalize_text(candidate)
        if (
            2 <= len(candidate.split()) <= 6
            and not _detect_links(candidate)
            and not _detect_email(candidate)
            and not PHONE_PATTERN.fullmatch(candidate)
            and not _section_marker(candidate)[0]
            and not any(char.isdigit() for char in candidate)
            and not any(term in normalized for term in ROLE_TERMS | EDUCATION_TERMS)
        ):
            return candidate
    return ""


def _detect_skills(text: str, catalog: list[str]) -> list[str]:
    normalized = normalize_text(text)
    detected = []
    for skill in catalog:
        normalized_skill = normalize_text(skill)
        if re.search(rf"(?<!\w){re.escape(normalized_skill)}(?!\w)", normalized):
            detected.append(skill)
    return _unique(detected)


def _detect_links(text: str) -> list[str]:
    links: list[str] = []
    for raw in text.split():
        candidate = raw.strip(" \t<>()[]{}|,;").rstrip(".")
        lowered = candidate.casefold()
        parseable = candidate
        if (
            lowered.startswith("www.")
            or not lowered.startswith(("http://", "https://"))
            and any(
                lowered.startswith(prefix)
                for prefix in ("linkedin.com/", "github.com/", "behance.net/")
            )
        ):
            parseable = f"https://{candidate}"
        parsed = urlparse(parseable)
        hostname = (parsed.hostname or "").rstrip(".")
        if parsed.scheme.casefold() in {"http", "https"} and "." in hostname:
            links.append(candidate)
    return _unique(links)


def _detect_email(text: str) -> str:
    allowed_local = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._+-")
    allowed_domain = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-")
    for raw in text.split():
        candidate = raw.strip(" \t<>()[]{}|,;:")
        if candidate.count("@") != 1:
            continue
        local, domain = candidate.split("@", 1)
        suffix = domain.rsplit(".", 1)[-1] if "." in domain else ""
        if (
            local
            and domain
            and len(suffix) >= 2
            and all(char in allowed_local for char in local)
            and all(char in allowed_domain for char in domain)
        ):
            return candidate
    return ""


def _detect_phone(text: str) -> str:
    match = PHONE_PATTERN.search(text[:200_000])
    return match.group(0) if match else ""


def _link_by_domain(links: list[str], domain: str) -> str:
    for link in links:
        parseable = link if "://" in link else f"https://{link}"
        hostname = (urlparse(parseable).hostname or "").rstrip(".").casefold()
        if hostname == domain or hostname.endswith(f".{domain}"):
            return link
    return ""


def _detect_city(text: str) -> str:
    match = CITY_PATTERN.search(text)
    return f"{match.group(1).strip()}/{match.group(2)}" if match else ""


_CONTACT_LABELS = frozenset(
    [
        "cel",
        "celular",
        "contact",
        "contato",
        "email",
        "fone",
        "github",
        "linkedin",
        "mail",
        "mobile",
        "ou",
        "phone",
        "portfolio",
        "site",
        "tel",
        "telefone",
        "website",
        "whatsapp",
    ]
)


def _only_contact(line: str) -> bool:
    """A line that says how to reach the person and nothing else."""
    links = set(_detect_links(line))
    email = _detect_email(line)
    if not (links or email or PHONE_PATTERN.search(line)):
        return False
    reach = links | {email}
    said = " ".join(
        word
        for word in PHONE_PATTERN.sub(" ", line).split()
        if word.strip(" \t<>()[]{}|,;:").rstrip(".") not in reach
    )
    words = re.findall(r"[a-z]{2,}", normalize_text(said))
    return all(word in _CONTACT_LABELS for word in words)


def _meaningful_lines(lines: list[str]) -> list[str]:
    cleaned = (without_marker(line).rstrip(" \t-*•") for line in lines)
    return [line for line in cleaned if line and not _only_contact(line)]


def _short_summary(
    summary_lines: list[str],
    education: list[str],
    skills: list[str],
) -> str:
    """Return at most three explicit summary lines or a conservative local synthesis."""
    explicit = _meaningful_lines(summary_lines)[:3]
    if explicit:
        return " ".join(explicit)[:600].strip()

    parts: list[str] = []
    if education:
        parts.append(education[0].splitlines()[0])
    if skills:
        parts.append(f"Competências principais: {', '.join(skills[:6])}.")
    return " ".join(parts)[:400].strip()


def _infer_lines(lines: list[str], terms: set[str]) -> list[str]:
    return [
        line
        for line in lines
        if any(term in normalize_text(line) for term in terms) and len(line.split()) >= 2
    ]


def _join_block(lines: list[str]) -> str:
    return "\n".join(_meaningful_lines(lines)).strip()


def _group_blocks(lines: list[str], starts_block: Callable[[str], bool]) -> list[str]:
    """Group heading content, only splitting when a credible new item starts."""
    cleaned = _meaningful_lines(lines)
    if not cleaned:
        return []

    blocks: list[list[str]] = []
    current: list[str] = []
    for line in cleaned:
        if current and starts_block(line):
            blocks.append(current)
            current = []
        current.append(line)
    if current:
        blocks.append(current)
    return _unique([_join_block(block) for block in blocks])


def _starts_experience(line: str) -> bool:
    normalized = normalize_text(line)
    has_role = any(re.search(rf"\b{re.escape(term)}\b", normalized) for term in ROLE_TERMS)
    has_period = bool(PERIOD_PATTERN.search(normalized))
    has_header_separator = bool(re.search(r"\s[-–—|]\s", line))
    return has_period and (has_role or has_header_separator)


def _starts_project(line: str) -> bool:
    normalized = normalize_text(line)
    prefix = line.split(":", 1)[0].strip()
    normalized_prefix = normalize_text(prefix)
    named_project = (
        ":" in line
        and 1 <= len(prefix.split()) <= 8
        and normalized_prefix not in PROJECT_DETAIL_LABELS
    )
    explicit_project = any(term in normalized for term in PROJECT_TERMS)
    return named_project or (explicit_project and len(line.split()) <= 18)


def _starts_education(line: str) -> bool:
    normalized = normalize_text(line)
    return any(term in normalized for term in EDUCATION_TERMS)


def _starts_course(line: str) -> bool:
    normalized = normalize_text(line)
    return any(term in normalized for term in COURSE_TERMS)


def _split_list_items(lines: list[str], *, split_and: bool = False) -> list[str]:
    items: list[str] = []
    for line in _meaningful_lines(lines):
        fragments = [line]
        for separator in (",", ";", "/", "|", "•", "·"):
            fragments = [part for fragment in fragments for part in fragment.split(separator)]
        if split_and:
            split_fragments: list[str] = []
            for fragment in fragments:
                current: list[str] = []
                for word in fragment.split():
                    if word.casefold() in {"e", "and"}:
                        if current:
                            split_fragments.append(" ".join(current))
                            current = []
                    else:
                        current.append(word)
                if current:
                    split_fragments.append(" ".join(current))
            fragments = split_fragments
        items.extend(fragment.strip(" .:-") for fragment in fragments)
    return _unique(items)


def _strip_skill_category_prefix(line: str) -> str:
    return SKILL_CATEGORY_PREFIX_PATTERN.sub("", line, count=1).strip()


def _is_technical_skill_chip(item: str) -> bool:
    normalized = normalize_text(item)
    soft_skills = {normalize_text(skill) for skill in SOFT_SKILL_CATALOG}
    languages = {normalize_text(language) for language in LANGUAGE_CATALOG}
    return bool(
        normalized
        and normalized not in SKILL_CATEGORY_NAMES
        and normalized not in soft_skills
        and normalized not in languages
        and len(item.split()) <= 4
        and len(item) <= 40
    )


def _technical_skill_chips(lines: list[str], clean_text: str) -> list[str]:
    chips = []
    cleaned_lines = [_strip_skill_category_prefix(line) for line in lines]
    for item in _split_list_items(cleaned_lines):
        item = _strip_skill_category_prefix(item)
        if _is_technical_skill_chip(item):
            chips.append(item)
        else:
            chips.extend(_detect_skills(item, SKILL_CATALOG))
    return _unique([*chips, *_detect_skills(clean_text, SKILL_CATALOG)])


def _combined_education_and_courses(
    sections: list[ResumeSection],
) -> tuple[list[str], list[str]]:
    education_lines = _section_lines(sections, "education")
    education = _group_blocks(
        [line for line in education_lines if not _starts_course(line) or _starts_education(line)],
        _starts_education,
    )
    courses = _group_blocks(
        [line for line in education_lines if _starts_course(line) and not _starts_education(line)],
        _starts_course,
    )
    courses.extend(_group_blocks(_section_lines(sections, "courses"), _starts_course))
    return _unique(education), _unique(courses)


def parse_resume_text(text: str, source_type: str = "text") -> ResumeProfileSchema:
    """Extract a reviewable profile from resume text."""
    clean_text = (text or "").strip()
    if not clean_text:
        return ResumeProfileSchema(source_type=source_type)

    lines = [line.strip() for line in clean_text.splitlines() if line.strip()]
    sections = split_sections(lines)
    links = _detect_links(clean_text)
    experience_lines = _section_lines(sections, "experiences")
    project_lines = _section_lines(sections, "projects")
    education, courses = _combined_education_and_courses(sections)

    experiences = _group_blocks(experience_lines, _starts_experience)
    projects = _group_blocks(project_lines, _starts_project)
    if not experiences:
        experiences = _unique(_infer_lines(lines, ROLE_TERMS))
    if not projects:
        projects = _unique(_infer_lines(lines, PROJECT_TERMS))
    if not education:
        education = _unique(_infer_lines(lines, EDUCATION_TERMS))

    skills = _technical_skill_chips(_section_lines(sections, "skills"), clean_text)
    soft_skills = _unique(
        [
            *_split_list_items(_section_lines(sections, "soft_skills"), split_and=True),
            *_detect_skills(clean_text, SOFT_SKILL_CATALOG),
        ]
    )

    return ResumeProfileSchema(
        name=_detect_name(lines),
        email=_detect_email(clean_text),
        phone=_detect_phone(clean_text),
        city=_detect_city(clean_text),
        linkedin=_link_by_domain(links, "linkedin.com"),
        github=_link_by_domain(links, "github.com"),
        portfolio=next(
            (
                link
                for link in links
                if any(
                    domain in link.lower()
                    for domain in ["behance", "vercel", "netlify", "github.io"]
                )
            ),
            "",
        ),
        summary=_short_summary(_section_lines(sections, "summary"), education, skills),
        education=education,
        experiences=experiences,
        projects=projects,
        courses=courses,
        certifications=_group_blocks(_section_lines(sections, "certifications"), _starts_course),
        skills=skills,
        soft_skills=soft_skills,
        languages=_unique(
            [
                *_split_list_items(_section_lines(sections, "languages")),
                *_detect_skills(clean_text, LANGUAGE_CATALOG),
            ]
        ),
        links=links,
        keywords=extract_keywords(clean_text, limit=40),
        raw_text=clean_text,
        source_type=source_type,
    )


def parse_resume_file(filename: str, content: bytes) -> ResumeProfileSchema:
    """Parse a TXT, PDF, or DOCX resume supplied as bytes."""
    from modules.parsers.document_ingestion import LocalDocumentIngestionPipeline

    suffix = Path(filename).suffix.lower()
    if suffix not in {".txt", ".pdf", ".docx"}:
        raise ValueError("Formato não suportado. Use TXT, PDF ou DOCX.")
    document = LocalDocumentIngestionPipeline().ingest(Path(filename).name, content)
    text = "\n".join(page.text for page in document.pages)
    return parse_resume_text(text, source_type=suffix.lstrip("."))
