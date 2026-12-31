"""Requirements as the vacancy states them, one per item, with what is mandatory kept apart.

Reading the ad's own lines covers every profession; a fixed list of technologies only saw IT.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from modules.core.text_utils import extract_keywords, normalize_text

MAX_JOB_TERMS = 40
MAX_REQUIREMENTS = 40

_LEAD = r"^[\s#*•·–—-]*"
_PREFERRED = (
    r"(?:requisitos? |qualificacoes )?(?:desejave(?:l|is)|diferencia(?:l|is))|"
    r"(?:sera?|seria|sao)? ?(?:um |considerados? )?(?:diferencial|plus)\b|nice to have|"
    r"preferred(?: qualifications| requirements| skills)?|bonus(?: points| skills)?|good to have"
)
_REQUIRED = (
    r"(?:pre-?)?requisitos?|(?:minimum |basic |key )?(?:requirements?|qualifications)|qualificacoes|"
    r"o que (?:esperamos|buscamos|procuramos|voce precisa)|"
    r"what (?:you|we)[\w'’ ]*(?:bring|need|looking for)|who you are|perfil (?:desejado|esperado)|"
    r"(?:principais )?conhecimentos?|habilidades|competencias|skills|must have|formacao(?: exigida)?"
)
_OTHER = (
    r"beneficios?|benefits?|perks|sobre (?:a|o|nos)\b|about\b|quem somos|o que oferecemos|"
    r"oferecemos|what we offer|we offer|remuneracao|salario|salary|como se candidatar|how to apply|"
    r"processo seletivo|diversidade|equal opportunity|(?:principais )?(?:responsabilidades|"
    r"atividades|atribuicoes)|responsibilities|what you[\w'’]* ?(?:ll|will)? ?do|"
    r"local(?:izacao)?|location|horario|jornada|modalidade|contrato|empresa|"
    r"(?:pay|salary|compensation)(?: range)?\b|compensation|faixa salarial|bolsa auxilio|"
    r"physical (?:demands|requirements)|work(?:ing)? (?:environment|conditions|schedule)|"
    r"(?:proximas )?etapas|(?:hiring|interview|selection) process|next steps|venha\b|join us|"
    r"candidate-se|inscreva-se|apply now|observacoes?|informacoes adicionais|"
    r"o que (?:voce )?(?:vai|ira) fazer|(?:seu|no) dia a dia|suas? (?:principais )?(?:atividades|"
    r"atribuicoes|responsabilidades)|sua missao|(?:seus )?desafios|vantagens|noss[oa]s? "
    r"(?:cultura|empresa|historia|valores|time)|por que trabalhar|why (?:join|work)"
)
_HEADINGS = [
    ("preferred", re.compile(rf"{_LEAD}(?:{_PREFERRED})(?P<rest>.*)$")),
    ("required", re.compile(rf"{_LEAD}(?:{_REQUIRED})\b(?P<rest>.*)$")),
    ("other", re.compile(rf"{_LEAD}(?:{_OTHER})(?P<rest>.*)$")),
]
# Titles inside the requirements: they group what is asked and are not asked themselves.
_SUBTITLE = re.compile(
    r"(?:(?:documentos?|documentacao|certificacoes|certificados?|cursos|treinamentos)"
    r"(?: (?:exigid|necessari|obrigatori|requerid)[oa]s?)?|idiomas?|linguas|"
    r"experiencias?(?: (?:profissional|previa|anterior|exigida))?|escolaridade|(?:requisitos )?"
    r"(?:tecnicos|comportamentais|pessoais|obrigatorios|minimos|gerais)|ferramentas|tecnologias|"
    r"registro profissional|perfil (?:comportamental|pessoal|profissional|tecnico)|"
    r"outr[oa]s(?: (?:requisitos|exigencias|conhecimentos))?|disponibilidade|hard skills|soft skills|education|certifications?|licen[cs]es?"
    r"(?: (?:and|&) certifications?)?|languages?|experience|training|tools|technical|"
    r"behaviou?ral)"
)
_OPEN_END = re.compile(
    r"(?:,|\b(?:a|ao|com|da|das|de|do|dos|e|em|na|nas|no|nos|o|ou|para|por|and|at|for|in|of|on|or|"
    r"the|to|with))$"
)
# What may stand between an item and its mark. It is read from its first character only: tried from
# each one, "Python----…" costs the square of its length.
_RUN = r"(?<![\s(\[–—,-])[\s(\[–—,-]*"
_PREFERRED_MARK = re.compile(
    rf"{_RUN}(?:(?:ser[áa]|[ée]|seria) (?:um )?)?"
    r"(?:desej[áa]vel|diferencial|preferencialmente|nice to have|a plus|preferred) ?[)\]]? ?",
    re.IGNORECASE,
)
_REQUIRED_MARK = re.compile(
    rf"{_RUN}(?:obrigat[óo]ri[oa]s?|necess[áa]ri[oa]s?|required|mandatory) ?[)\]]? ?$",
    re.IGNORECASE,
)
_DECLARATION = re.compile(
    r" (?:ser[áa]|seria|[ée]|s[ãa]o|is|are) (?:consideradas? |considerados? )?(?:um |a )?"
    r"(?:(?P<required>obrigat[óo]ri\w+|necess[áa]ri\w+|required|mandatory)|"
    r"diferencia(?:l|is)|desej[áa]ve(?:l|is)|plus|preferred)\b[\s.;!]*$",
    re.IGNORECASE,
)
# "Não é necessário experiência", "Degree not required": the ad says it does not ask for it.
_WAIVED = re.compile(
    r"\bnao (?:e |sao |ha )?(?:necessari|obrigatori|preciso|exigid|exigimos|requerid|precisa|"
    r"necessidade)|\bdispensa(?:mos|-se)?\b|\bsem necessidade\b|"
    r"\bnot (?:\w+ )?(?:required|necessary|needed|mandatory|a requirement)\b|"
    r"\bno (?:[\w'’-]+ ){1,5}(?:is |are )?(?:required|necessary|needed)\b|"
    r"^sem experiencia\b|^no (?:prior |previous )?experience\b"
)
# After a waiver, "marketing ou SAP" is still what is waived; a degree or a licence is not.
_STANDS_ALONE = re.compile(
    r"^(?:ensino|superior|nivel|graduacao|curso tecnico|tecnico em|cnh|nr-? ?\d|registro|high school|"
    r"bachelor\S*|degree|driver\S* licen[cs]e)\b"
)
_BUT_WANTED = re.compile(r"\b(?:desejave|diferencia|preferencia|nice to have|a plus|preferred)")
_MONEY = re.compile(
    r"(?:R\$|US\$|[$€£])\s*\d|\bvale[- ](?:refeic|aliment|transport)", re.IGNORECASE
)
_BULLET = re.compile(r"^\s*(?:[*•·●▪◦➢✓–—-]\s*|\d{1,2}[.)]\s+)\S")
_LICENCE = re.compile(r"\b(?:cnh|carteira|habilita[çc][ãa]o|categorias?)\b", re.IGNORECASE)
_LEAD_IN = re.compile(
    r"^(?:(?:s[óo]lid[oa]s?|bom|boa|bons|boas|amplo|strong|solid|proven|good) )?"
    r"(?:(?:experi[êe]ncias?|viv[êe]ncia|conhecimentos?|dom[íi]nio|no[çc][õo]es|familiaridade|"
    r"habilidades?|profici[êe]ncia)(?: (?:pr[ée]vi[oa]s?|comprovad[oa]s?|avan[çc]ad[oa]s?|"
    r"b[áa]sic[oa]s?|s[óo]lid[oa]s?|pr[áa]tic[oa]s?))? (?:com|em|de|do|da|no|na|nos|nas) |"
    r"(?:experience|knowledge|proficiency|familiarity|expertise) (?:with|in|of|using)? ?)",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class StatedRequirement:
    text: str
    importance: Literal["required", "preferred"]


_ONE_LETTER = frozenset({"c", "r"})  # the two languages whose whole name is a letter


def stated_requirements(job_text: str) -> list[StatedRequirement]:
    """Read the requirement items; empty when the ad has no section that announces them."""
    found: dict[str, StatedRequirement] = {}
    for section, line in _sectioned_lines(job_text):
        for text, importance in _items(line, section):
            key = normalize_text(text)
            if (len(key) < 2 and key not in _ONE_LETTER) or key in found:
                continue
            found[key] = StatedRequirement(text=text[:240], importance=importance)
    return list(found.values())[:MAX_REQUIREMENTS]


_DUTIES = re.compile(
    rf"{_LEAD}(?:(?:principais )?(?:responsabilidades|atividades|atribuicoes)|o que voce (?:vai|ira) "
    r"fazer|(?:key )?responsibilities|duties|what you[\w'’]* ?(?:ll|will)? ?do)\b[^:.]{0,30}:?(?P<rest>.*)$"
)


def stated_duties(job_text: str, *, limit: int = 20) -> list[str]:
    """What the person would do, from the section of the ad that lists it."""
    duties: list[str] = []
    inside = False
    for raw in filter(None, (" ".join(line.split()) for line in job_text.splitlines())):
        bullet = bool(_BULLET.match(raw))
        opened = None if bullet else _DUTIES.match(normalize_text(raw))
        if opened:
            inside = True
            raw = raw.partition(":")[2].strip()
        elif not bullet and _heading(raw) is not None:
            inside = False
        text = raw.lstrip("*•·●▪◦➢✓–—- ").rstrip(" .;")
        if inside and text:
            duties.append(text[:240])
    return duties[:limit]


def job_terms(job_text: str, *, limit: int = MAX_JOB_TERMS) -> list[str]:
    """Return the words a vacancy asks for, read from its requirements when it has that section.

    Company presentations and benefits usually come first; taking the first words of the ad made
    coverage measure the employer's marketing instead of the requirements.
    """
    selected = "\n".join(item.text for item in stated_requirements(job_text))
    scoped = extract_keywords(selected, limit=limit)
    return scoped if len(scoped) >= 3 else extract_keywords(job_text, limit=limit)


def _sectioned_lines(job_text: str) -> list[tuple[str, str]]:
    lines: list[tuple[str, str]] = []
    current = "other"
    bulleted = False
    # A page pasted as text brings long runs of spaces; the patterns here expect single ones.
    source = [" ".join(raw.split()) for raw in job_text.splitlines() if raw.strip()]
    for raw in source:
        heading = _heading(raw)
        if heading is not None:
            current, bulleted = heading, False
            rest = raw.partition(":")[2]  # "Requisitos: Python, SQL" on one line
            if rest.strip():
                lines.append((current, rest))
            continue
        if _BULLET.match(raw):
            bulleted = True
        elif current != "other":
            label, _, rest = raw.partition(":")
            titles = re.split(r" (?:e|and|&) | ?/ ?", normalize_text(label))
            if all(_SUBTITLE.fullmatch(title) for title in titles):
                bulleted = False
                if rest.strip():  # "Idiomas: inglês avançado"
                    lines.append((current, rest))
                continue
            if bulleted and _continues(lines[-1][1], raw):
                lines[-1] = (current, f"{lines[-1][1].rstrip()} {raw.strip()}")
                continue
            if bulleted and raw.strip()[:1].isupper() and not _LEAD_IN.match(raw.strip()):
                # The list has ended: what follows is another part of the ad, not one more item.
                current, bulleted = "other", False
        lines.append((current, raw))
    return [
        item
        for section, line in lines
        for item in ([(section, line)] if section != "other" else _declared_in_prose(line))
    ]


def _continues(previous: str, raw: str) -> bool:
    """The item did not fit in one line of the ad and goes on in the next."""
    if _OPEN_END.search(normalize_text(previous)):
        return True
    text = raw.strip()
    first = normalize_text(text).partition(" ")[0]
    return not text[:1].isupper() and (len(previous) >= 40 or bool(_OPEN_END.search(first)))


def _declared_in_prose(line: str) -> list[tuple[str, str]]:
    """ "SQL será um diferencial" outside any section still says what it is."""
    declared: list[tuple[str, str]] = []
    for sentence in re.split(r"(?<=[.;!]) ", line):
        match = _DECLARATION.search(sentence)
        waived = _WAIVED.search(normalize_text(sentence))
        if match and sentence[: match.start()].strip() and not waived:
            section = "required" if match["required"] else "preferred"
            declared.append((section, sentence[: match.start()]))
    return declared


def _heading(raw: str) -> str | None:
    line = normalize_text(raw)
    bullet = re.match(r"[*•·–—-]\s", line)
    for name, pattern in _HEADINGS:
        match = pattern.match(line)
        if match is None:
            continue
        rest = match["rest"]
        label = line.partition(":")[0] if ":" in rest else line
        # A sentence, or a bullet, that merely starts with the word is not a heading.
        if ":" in rest and len(label.split()) <= 6:
            return name
        if (
            not bullet
            and len(rest.split()) <= 3
            and not re.match(r"\s*(?:com|em|de|in|of)\b", rest)
        ):
            return name
    return None


def _items(line: str, section: str) -> list[tuple[str, Literal["required", "preferred"]]]:
    items: list[tuple[str, Literal["required", "preferred"]]] = []
    for part in re.split(
        r" ?; ?|(?<=\w)\. (?=[A-ZÀ-Ý])", line.lstrip(" \t#*•·–—-").rstrip(" \t*•·–—-")
    ):
        plain = normalize_text(part)
        if _MONEY.search(part):
            continue
        waived = _WAIVED.search(plain)
        if waived:
            # "Inglês não é obrigatório, mas é um diferencial" is still something they value.
            wanted = _BUT_WANTED.search(plain) and part[: waived.start()].strip(" ,–—-")
            if wanted:
                items.append((wanted, "preferred"))
                continue
            part = _still_asked(part)
        for text in _split_list(part.rstrip(" .")):
            importance: Literal["required", "preferred"] = (
                "preferred" if section == "preferred" else "required"
            )
            if _PREFERRED_MARK.search(text):
                importance = "preferred"
                text = _PREFERRED_MARK.sub(" ", text)
            text = _REQUIRED_MARK.sub("", text).strip(" \t.,;:–—-")
            if text:
                items.append((text, importance))
    return items


def _still_asked(part: str) -> str:
    """ "Ensino médio completo, não é necessário experiência": only the experience is waived."""
    before, after = [*re.split(r"[,;]? (?:mas|porém|but) ", part, maxsplit=1), ""][:2]
    clauses = re.split(r" ?[,(] ?| [–—-] ", before)
    position = next(
        (i for i, clause in enumerate(clauses) if _WAIVED.search(normalize_text(clause))), 0
    )
    said = _WAIVED.sub(" ", normalize_text(clauses[position]))
    # "Inglês (não obrigatório)": alone, the waiver is about what came before it.
    kept = clauses[:position] if re.search(r"[a-z]{4,}", said) else []
    kept += [text for text in clauses[position + 1 :] if _STANDS_ALONE.search(normalize_text(text))]
    return ", ".join([*kept, _DECLARATION.sub("", after).strip()] if after else kept)


def _split_list(text: str) -> list[str]:
    """Split "Python, SQL e Power BI" into items; leave a sentence or an alternative whole."""
    if re.search(r"\s(?:ou|or)\s", text):
        return [text]
    lead = _LEAD_IN.match(text)
    body = text[lead.end() :] if lead else text
    pieces = [piece.strip() for piece in re.split(r", ?(?:e |and )?| (?:e|and) ", body) if piece]
    if len(pieces) < 2 or any(len(piece.split()) > 3 for piece in pieces):
        return [text]
    if any(re.fullmatch(r"[A-E]{1,2}", piece) for piece in pieces) and _LICENCE.search(text):
        return [text]  # "CNH B e D" is one requirement with two classes
    # "direito do trabalho e audiências" is one requirement; a list has commas or proper names.
    if "," not in body and not all(piece[:1].isupper() for piece in pieces):
        return [text]
    return pieces


__all__ = ["MAX_JOB_TERMS", "StatedRequirement", "job_terms", "stated_requirements"]
