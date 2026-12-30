"""What a line really claims: which parts are affirmed, denied, wished or not finished.

"Nunca usei SAP" names SAP and proves the opposite; "Superior incompleto" names a degree nobody has
yet. A line is cut into segments and each one keeps its standing, so a denial never erases the rest
of the line and a qualifier never travels to a neighbour ("inglês básico, espanhol avançado").
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from modules.core.text_utils import normalize_text, tokenize

Standing = Literal["affirmed", "unfinished", "unsure", "denied"]

LEVELS = {
    "basico": 1,
    "basic": 1,
    "iniciante": 1,
    "beginner": 1,
    "intermediario": 2,
    "intermediate": 2,
    "avancado": 3,
    "avancada": 3,
    "advanced": 3,
    "fluente": 4,
    "fluencia": 4,
    "fluent": 4,
    "fluency": 4,
    "nativo": 5,
    "nativa": 5,
    "native": 5,
    "basica": 1,
    "intermediaria": 2,
}
LANGUAGE_SKILL = re.compile(
    r"\b(?:leitura|escrita|conversacao|fala|compreensao|reading|writing|speaking|listening)\b"
)
DURATION = re.compile(
    r"(?:\b(?:ha |por )?(?:mais de|pelo menos|(?:no )?minimo(?: de)?|ao menos|at least|more than|over|"
    r"minimum(?: of)?) )?\b(?:\d+|uma?|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|doze|"
    r"quinze|vinte|one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty)"
    r"(?:\s*\(\w+\))?\s*\+?\s*(?:anos?|mes(?:es)?|years?|months?|yrs?)\b|\banos de\b|\byears of\b"
)

_DEGREES: list[tuple[int, re.Pattern[str]]] = [
    (7, re.compile(r"\b(?:doutorado|doutor[a]? em|ph\.?d|doctorate)\b")),
    (6, re.compile(r"\b(?:mestrado|mestre em|master(?:s)? (?:degree|in|of)|m\.?sc)\b")),
    (5, re.compile(r"\b(?:posgraduacao|especializacao|mba|postgraduate|lato sensu)\b")),
    (
        4,
        re.compile(
            r"\b(?:(?:ensino|nivel|curso|formacao|diploma) superior|graduacao|graduad[oa]|"
            r"superior (?:completo|incompleto|concluido|cursando|em|de)|bachare\w*|licenciatura|"
            r"licenciad[oa] em|tecnolog[oa] em|bachelors?|undergraduate|"
            r"(?:college|university) degree|degree in)\b|\bsuperior$"
        ),
    ),
    (
        3,
        re.compile(
            r"\b(?:tecnic[oa] em|(?:curso|ensino|nivel) tecnico|formacao tecnica|"
            r"technical (?:degree|course|diploma))\b"
        ),
    ),
    (2, re.compile(r"\b(?:(?:ensino|nivel) medio|segundo grau|high school)\b")),
    (1, re.compile(r"\b(?:ensino|nivel) fundamental\b")),
]
EDUCATION_WORDS = frozenset(
    [
        "superior",
        "graduacao",
        "posgraduacao",
        "especializacao",
        "mba",
        "postgraduate",
        "mestrado",
        "mestre",
        "master",
        "masters",
        "doutorado",
        "doutor",
        "doutora",
        "phd",
        "doctorate",
        "ensino",
        "medio",
        "nivel",
        "fundamental",
        "high",
        "school",
        "college",
        "university",
        "undergraduate",
        "tecnologo",
        "tecnologa",
        "diploma",
        "concluido",
        "concluida",
    ]
)
# An unfinished level still proves the one it requires: who is at university finished school.
_ALREADY_FINISHED = {7: 4, 6: 4, 5: 4, 4: 2}

_CATALOGUED = r"NR|ISO(?:/IEC)?|IEC|NBR|OHSAS|CPA|RDC|ASTM|ASME|SAE|DIN"
_CODE = re.compile(
    rf"\b(?P<name>(?i:{_CATALOGUED})|[A-Z]{{2,8}})(?P<gap>[ -]?)(?P<first>\d{{1,6}})\b(?::\d{{4}}\b)?"
    r"(?P<more>(?:\s*(?:,|/|\be\b|\band\b|&)\s*\d{1,5}\b(?!\s*(?:anos?|mes|years?|months?)))*)"
    r"(?!\s*\+?\s*(?:anos?|mes|years?|months?|yrs?))"
)
_STRICT = re.compile(r"(?:nr|iso|isoiec|iec|nbr|ohsas|cpa|rdc|astm|asme|sae|din)\d+|cnh[a-e]")
_LICENCE = re.compile(
    r"\bcarteira (?:nacional )?de (?:habilita[çc][ãa]o|motorista)\b", re.IGNORECASE
)
_CNH = re.compile(
    r"\b[Cc][Nn][Hh]\b[\s:(–-]*(?:(?i:categorias?|cat\.?|tipo)\s*[\"“]?(?P<named>[A-Ea-e]{1,2})\b"
    r"|(?P<bare>[B-D]|A[B-E])\b|(?P<last>[AE])(?=\s*(?:$|[,.;)/]|ou\b|or\b)))"
    r"(?P<more>(?:\s*(?:,|/|\bou\b|\be\b)\s*[A-E]\b)*)"
)
_DRIVES_TOO = {"c": "bc", "d": "bcd", "e": "bcde"}

_BREAK = re.compile(
    r"(?P<hard>[.;!?](?=\s|$)|\b(?:mas|porem|contudo|entretanto|but|however|although)\b)"
    r"|(?P<soft>,(?=\s)|[()|•·]|\s[–—-]\s|\s(?:e|and)\s)"
)
_DENIAL = re.compile(
    r"\b(?:nao (?:tenho|possuo|tive|trabalhei|atuei|sei|domino|conheco|uso|usei|utilizo|utilizei|"
    r"falo|operei|sou|ha)|sem (?:nenhuma )?(?:experiencia|vivencia|conhecimento)|nunca|ainda nao|"
    r"(?:have|has|had|am|is) (?:not|never)|never|not yet|no (?:experience|knowledge)|"
    r"no (?=[^.;]*\byet\b)|(?:do|did|does) ?n[o'’]?t (?:have|know|use|speak)|dont (?:have|know|use|"
    r"speak)|lack(?:s|ing)?|not familiar|"
    r"(?:quero|gostaria de|pretendo|desejo|busco|espero) (?:aprender|estudar|conhecer|fazer|obter|"
    r"trabalhar|atuar|me especializar)|(?:tenho )?interesse em|"
    r"(?:want|would like|hope|plan|hoping|wish) to|(?:interested|interest) in|"
    r"(?:still|currently) learning|aprendendo)\b"
)
_WITHOUT = re.compile(
    r"\b(?:sem|without)\s+(?:an?\s+|o\s+|a\s+|any\s+|nenhuma?\s+)?\S+"
    r"(?:\s+(?!(?:com|em|para|por|no|na|with|in|for|at|de)\b)\S+){0,2}"
)
_NOT_FINISHED = re.compile(
    r"\b(?:incomplet[oa]|cursando|trancad[oa]|trancou|tranquei|interrompid[oa]|abandonad[oa]|"
    r"nao (?:conclui|terminei|completei|concluid[oa])|(?:em processo|em fase) de (?:emissao|obtencao|"
    r"conclusao|formacao)|em (?:emissao|formacao)|previsao de (?:conclusao|formatura|termino)|"
    r"(?:conclusao|formatura|termino) previst[oa]|estudante de|estudando|in progress|ongoing|"
    r"incomplete|unfinished|pursuing|student|expected (?:in )?(?:\w+ )?\d{4}|"
    r"expected (?:graduation|completion)|vencid[oa]|expirad[oa]|caducad[oa]|expired|lapsed)\b"
    r"|(?<!projetos )(?<!projeto )(?<!obras )(?<!obra )(?<!processos )(?<!contratos )"
    r"\bem andamento\b"
    r"|\b(?:registro|licenca|carteira|inscricao|license|licence|registration)\b.{0,30}"
    r"\b(?:suspens[oa]|cassad[oa]|cancelad[oa]|inativ[oa]|suspended|revoked|inactive)\b"
)
_AT_UNIVERSITY = re.compile(r"\b(?:cursando|estudante de|student|pursuing)\b")
_ACCEPTS = re.compile(
    r"\b(?:cursando|em andamento|incomplet[oa]|estudante|a partir do \d|matriculad[oa]|in progress|"
    r"pursuing|enrolled|student)\b"
)
_VERB_ONLY = frozenset(
    [
        "usei",
        "uso",
        "tive",
        "trabalhei",
        "atuei",
        "fiz",
        "utilizei",
        "utilizo",
        "used",
        "worked",
        "had",
        "yet",
        "ainda",
        "no",
        "momento",
        "a",
        "o",
        "um",
        "uma",
        "de",
        "com",
        "em",
        "isso",
        "ele",
        "ela",
        "it",
        "them",
        "with",
        "ensino",
        "curso",
        "superior",
        "graduacao",
        "tecnico",
        "previsto",
        "prevista",
        "para",
        "in",
        "expected",
        "bachelor",
        "degree",
    ]
)


@dataclass(frozen=True, slots=True)
class Segment:
    text: str
    standing: Standing = "affirmed"

    @property
    def levels(self) -> tuple[int, ...]:
        return tuple(LEVELS[word] for word in tokenize(self.text) if word in LEVELS)

    @property
    def education(self) -> int:
        return _degree(self.text)

    def degree(self, *, unfinished: bool = False) -> int:
        """The level this segment proves; an unfinished one proves only what it is built on."""
        if self.standing == "affirmed":
            return self.education
        if unfinished and self.standing == "unfinished":
            # "Cursando Direito" is a degree under way, although it does not name the level.
            return self.education or (4 if _AT_UNIVERSITY.search(self.text) else 0)
        if self.standing == "unfinished":
            return _ALREADY_FINISHED.get(self.education, 0)
        return 0


@dataclass(frozen=True, slots=True)
class Claim:
    line: str
    segments: tuple[Segment, ...]

    @property
    def affirmed(self) -> str:
        return " , ".join(item.text for item in self.segments if item.standing == "affirmed")

    @property
    def denied(self) -> str:
        return " , ".join(item.text for item in self.segments if item.standing == "denied")

    @property
    def stated(self) -> str:
        return " , ".join(item.text for item in self.stated_segments)

    @property
    def stated_segments(self) -> tuple[Segment, ...]:
        return tuple(item for item in self.segments if item.standing != "denied")

    @property
    def unfinished(self) -> bool:
        return any(item.standing in {"unfinished", "unsure"} for item in self.segments)


def plain(text: str) -> str:
    """Accent-free text where a code is one word: "NR 10 e 35" also reads "nr10 nr35"."""
    named = _LICENCE.sub("CNH", text)
    named = _CNH.sub(_spell_licence, named)
    named = _CODE.sub(_spell_code, named)
    normalized = re.sub(r"\bpos[ -]graduacao\b", "posgraduacao", normalize_text(named))
    return re.sub(r"['’](?:s\b)?", "", normalized)


def is_strict_code(word: str) -> bool:
    """A standard, an exam or a licence class: another number is another thing."""
    return bool(_STRICT.fullmatch(word))


def education_asked(statement: str) -> int:
    """The level of education a requirement asks for; technical courses are compared by name."""
    level = _degree(plain(statement))
    return 0 if level in {1, 3} else level


def accepts_unfinished(statement: str) -> bool:
    return bool(_ACCEPTS.search(normalize_text(statement)))


@lru_cache(maxsize=4096)
def read_claims(line: str) -> Claim:
    """Cut a line into segments and tell what the person says about each one."""
    segments: list[Segment] = []
    after_denial = False
    text = plain(line)
    start = 0
    for match in [*_BREAK.finditer(text), None]:
        piece = text[start : match.start()] if match else text[start:]
        for segment in _read(piece.strip()):
            if after_denial and segment.standing == "affirmed":
                # "Nunca usei SAP, Oracle": a list may still be under the denial.
                segment = Segment(segment.text, "unsure")
            if _says_nothing_alone(segment) and segments:
                # "Enfermagem (cursando)", "SAP: nunca usei" speak about what came before.
                if segment.standing != "affirmed":
                    segments[-1] = Segment(segments[-1].text, segment.standing)
                    after_denial = after_denial or segment.standing == "denied"
                    continue
                segments[-1] = Segment(f"{segments[-1].text} {segment.text}", segments[-1].standing)
                continue
            segments.append(segment)
            after_denial = after_denial or (
                segment.standing == "denied" and not _WITHOUT.fullmatch(segment.text)
            )
        if match is None:
            break
        if match["hard"]:
            after_denial = False
        start = match.end()
    return Claim(line=line, segments=tuple(segments))


def _read(piece: str) -> list[Segment]:
    if not piece:
        return []
    denial = _DENIAL.search(piece)
    if denial:
        before, after = piece[: denial.start()].strip(" :"), piece[denial.end() :].strip()
        if before and _has_subject(after):
            return [*_read(before), Segment(piece[denial.start() :], "denied")]
        return [Segment(piece, "denied")]
    without = _WITHOUT.search(piece)
    if without:
        around = [piece[: without.start()].strip(), piece[without.end() :].strip()]
        kept = [segment for text in around for segment in _read(text) if _has_subject(text)]
        return [*kept[:1], Segment(without.group(0), "denied"), *kept[1:]]
    if _NOT_FINISHED.search(piece):
        return [Segment(piece, "unfinished")]
    return [Segment(piece)]


def _says_nothing_alone(segment: Segment) -> bool:
    """A segment with only a level or a qualifier belongs to what was said before it."""
    text = _NOT_FINISHED.sub(" ", _DENIAL.sub(" ", segment.text))
    words = [word for word in tokenize(text) if not word.isdigit()]
    if segment.standing == "affirmed":
        return bool(words) and all(word in LEVELS or word in {"nivel", "level"} for word in words)
    return all(word in _VERB_ONLY for word in words)


def _has_subject(text: str) -> bool:
    return any(word not in _VERB_ONLY for word in tokenize(text))


def _degree(text: str) -> int:
    return next((level for level, pattern in _DEGREES if pattern.search(text)), 0)


def _spell_code(match: re.Match[str]) -> str:
    name = match["name"].replace("/", "")
    catalogued = bool(re.fullmatch(_CATALOGUED, match["name"], re.IGNORECASE))
    first = match["first"]
    if not catalogued and (match["gap"] == "" or re.fullmatch(r"(?:19|20)\d\d", first)):
        return match.group(0)
    numbers = [first, *re.findall(r"\d+", match["more"])] if catalogued else [first]
    rest = "" if catalogued else match["more"]
    return " ".join([name, *(f"{name}{number}" for number in numbers)]) + rest


def _spell_licence(match: re.Match[str]) -> str:
    letters = (match["named"] or match["bare"] or match["last"]).lower()
    joined = " ".join(f"CNH{letter}" for letter in _classes(letters))
    more = re.findall(r"[A-E]", match["more"])
    if not more:
        return f"CNH {joined}"
    choice = " ou " if re.search(r"\bou\b", match["more"]) else " "
    return f"CNH {joined}" + "".join(
        f"{choice}CNH {' '.join(f'CNH{c}' for c in _classes(letter.lower()))}" for letter in more
    )


def _classes(letters: str) -> str:
    return "".join(dict.fromkeys("".join(_DRIVES_TOO.get(letter, letter) for letter in letters)))


__all__ = [
    "DURATION",
    "EDUCATION_WORDS",
    "LANGUAGE_SKILL",
    "LEVELS",
    "Claim",
    "Segment",
    "accepts_unfinished",
    "education_asked",
    "is_strict_code",
    "plain",
    "read_claims",
]
