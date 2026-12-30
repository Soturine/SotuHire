"""What a line really claims: which parts are affirmed, denied, wished or not finished.

"Nunca usei SAP" names SAP and proves the opposite; "Superior incompleto" names a degree nobody has
yet. A line is cut into segments and each one keeps its standing, so a denial never erases the rest
of the line and a qualifier never travels to a neighbour ("inglês básico, espanhol avançado").
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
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
_SHARED_LEVELS = {
    "basicos": "basico",
    "basicas": "basico",
    "intermediarios": "intermediario",
    "intermediarias": "intermediario",
    "avancados": "avancado",
    "avancadas": "avancado",
    "fluentes": "fluente",
}
LEVELS |= {plural: LEVELS[level] for plural, level in _SHARED_LEVELS.items()}
_LANGUAGES = frozenset(
    [
        "ingles",
        "espanhol",
        "frances",
        "alemao",
        "italiano",
        "portugues",
        "mandarim",
        "chines",
        "japones",
        "coreano",
        "russo",
        "arabe",
        "libras",
        "english",
        "spanish",
        "french",
        "german",
        "italian",
        "portuguese",
        "mandarin",
        "chinese",
        "japanese",
        "korean",
        "russian",
        "arabic",
    ]
)
_OPENS_WITH_LEVEL = re.compile(rf"^(?P<level>{'|'.join(LEVELS)}) (?:em|in) ")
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
            r"(?:college|university) degree|(?<!associate )degree in)\b|\bsuperior$"
        ),
    ),
    (
        3,
        re.compile(
            r"\b(?:tecnic[oa] em|(?:curso|ensino|nivel) tecnico|formacao tecnica|"
            r"technical (?:degree|course|diploma))\b"
        ),
    ),
    (2, re.compile(r"\b(?:(?:ensino|nivel) medio|(?:segundo|2o) grau|high school|ged)\b")),
    (1, re.compile(r"\b(?:ensino|nivel) fundamental\b")),
]
# "Secretária da graduação", "professora no ensino médio": where someone works, not what they have.
_A_PLACE = re.compile(
    r"\b(?:da|do|das|dos|na|no|nas|nos|para o|para a|of the|at the|"
    r"(?:escolas?|colegios?|cursos|alunos|turmas?|aulas?|professor\w*) (?:de|do|para))$"
)
_HOLDS_IT = re.compile(
    r"\b(?:conclu\w+|diploma|certificado|formad[oa]|formacao|complet\w+|finished|bacharel|"
    r"graduad[oa]|licenciad[oa]|mestre|doutora?|tecnolog[oa])\b"
)
# Usually taken after, or as, a university degree; the words alone do not say so.
LIKELY_DEGREE = re.compile(r"^(?:especializacao|tecnologia) em\b")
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

_CATALOGUED = r"NRs?|ISO(?:/IEC)?|IEC|NBR|OHSAS|CPA|RDC|ASTM|ASME|SAE|DIN"
_CODE = re.compile(
    rf"\b(?P<name>(?i:{_CATALOGUED})|[A-Z]{{2,8}})(?P<gap>[ -]?)(?P<first>\d{{1,6}})\b(?::\d{{4}}\b)?"
    r"(?P<more>(?:\s*(?:,|/|\be\b|\band\b|&)\s*\d{1,5}\b(?!\s*(?:anos?|mes|years?|months?)))*)"
    r"(?!\s*\+?\s*(?:anos?|mes|years?|months?|yrs?))"
)
_STRICT = re.compile(r"(?:nr|iso|isoiec|iec|nbr|ohsas|cpa|rdc|astm|asme|sae|din)\d+|cnh[a-e]")
_LICENCE = re.compile(
    r"\bcarteira (?:nacional )?de (?:habilita[çc][ãa]o|motorista)\b|"
    r"\bhabilita[çc][ãa]o(?=[\s:]+(?:(?:categorias?|cat\.?)[\s:]+)?(?-i:[A-E]{1,2})\b)|"
    # "Gestor da carteira B de clientes" manages clients.
    r"(?<!da )(?<!na )(?<!de )\bcarteira"
    r"(?=\s+(?:(?:categorias?|cat\.?)\s+)?(?-i:[A-E]{1,2})\b(?!\s+d[eo]\b))",
    re.IGNORECASE,
)
_CNH = re.compile(
    r"\b[Cc][Nn][Hh]\b(?:\s+(?i:definitiva|v[áa]lida|ativa|profissional))?[\s:(–\"“-]*"
    r"(?:,?\s*(?i:(?:na |de |da )?(?:categorias?|cat\.?|tipo))[\s:]*[\"“]?(?P<named>[A-Ea-e]{1,2})\b"
    r"|(?P<bare>[B-D]|A[B-E])\b|(?P<last>[AE])(?=\s*(?:$|[,.;)/]|ou\b|or\b|e\s+[A-E]\b)))"
    r"(?P<more>(?:\s*(?:,|/|\bou\b|\be\b)\s*[A-E]\b)*)"
)
_DRIVES_TOO = {"c": "bc", "d": "bcd", "e": "bcde"}

_BREAK = re.compile(
    r"(?P<hard>[.;!?](?=\s|$)|\b(?:mas|porem|contudo|entretanto|but|however|although)\b)"
    r"|(?P<soft>,(?=\s)|[()|•·]|\s[–—-]\s|\s(?:e|and)\s)"
)
_DENIAL = re.compile(
    r"\b(?:nao (?:tenho|possuo|tive|trabalhei|atuei|sei|domino|conheco|uso|usei|utilizo|utilizei|"
    r"falo|operei|sou|ha|fiz|faco|cursei|farei|realizei|obtive|tirei|estudei|atendi|trabalho|atuo)|"
    r"nao$|(?<=: )no$|zero (?:experiencia|experience|conhecimento)|(?:farei|cursarei|tirarei|"
    r"iniciarei|comecarei)|sem (?:nenhuma )?(?:experiencia|vivencia|conhecimento)|nunca|ainda nao|"
    r"(?:have|has|had|am|is) (?:not|never)|never|not yet|no (?:experience|knowledge)|"
    r"no (?=[^.;]*\byet\b)|(?:do|did|does) ?n[o'’]?t (?:have|know|use|speak)|dont (?:have|know|use|"
    r"speak)|lack(?:s|ing)?|not familiar|"
    r"(?:quero|gostaria de|pretendo|desejo|busco|espero) (?:aprender|estudar|conhecer|fazer|obter|"
    r"trabalhar|atuar|me especializar|tirar|cursar|iniciar|comecar|conseguir|realizar|concluir|"
    r"ingressar|migrar|me formar)|vou (?:fazer|tirar|cursar|iniciar|comecar)|(?:tenho )?interesse em|"
    r"(?:want|would like|hope|plan|hoping|wish) to|(?:interested|interest) in|"
    r"(?:still|currently) learning|aprendendo)\b|"
    r"^learning (?!(?:and|disab\w+|develop\w+|manage\w+|support|experience|specialist|design\w*|center|"
    r"centre|platform|technolog\w+|outcomes|analytics|environment)\b)"
)
_WITHOUT = re.compile(
    r"\b(?:sem|without)\s+(?:an?\s+|o\s+|a\s+|any\s+|nenhuma?\s+)?"
    r"(?:(?:uso|utilizacao|apoio|auxilio|acesso|necessidade|use) (?:de|do|da|a|ao|of) )?\S+"
    r"(?:\s+(?!(?:com|em|para|por|no|na|with|in|for|at|de)\b)\S+){0,2}"
)
_NOT_FINISHED = re.compile(
    r"\b(?:incomplet[oa]|cursando|trancad[oa]|trancou|tranquei|interrompid[oa]|abandonad[oa]|"
    r"nao (?:conclui|terminei|completei|concluid[oa])|(?:em processo|em fase) de (?:emissao|obtencao|"
    r"conclusao|formacao)|em (?:emissao|formacao)$|previsao de (?:conclusao|formatura|termino)|"
    r"(?:conclusao|formatura|termino) previst[oa]|estudando|in progress|ongoing|"
    r"incomplete|unfinished|pursuing|expected (?:in )?(?:\w+ )?\d{4}|"
    r"expected (?:graduation|completion)|vencid[oa]|expirad[oa]|caducad[oa]|expired|lapsed)\b"
    r"|(?<!projetos )(?<!projeto )(?<!obras )(?<!obra )(?<!processos )(?<!contratos )"
    r"\bem andamento\b"
    r"|\b(?:registro|licenca|carteira|inscricao|license|licence|registration|coren|crm(?! d[eo]\b)|crea|crefito|"
    r"crf|cro|crp|crc|cra|oab|cress|crmv|crn|cref|cau|creci|crbm|crq|mte|drt)\b.{0,30}"
    r"\b(?:suspens[oa]|cassad[oa]|cancelad[oa]|inativ[oa]|suspended|revoked|inactive)\b"
    # The person is the student: "orientei estudante de mestrado" is about someone else.
    r"|^(?:sou |atualmente |como )*estudante\b|^(?:i ?am |im )?(?:currently )?studying\b"
    r"|^student (?:nurse|teacher|pharmacist|doctor|intern)\b"
    r"|^(?:(?!\w+ed\b|taught\b)\w+ ){0,3}student(?=$| at\b| of\b| in\b)"
)
_LATER = "|".join(str(date.today().year + years) for years in range(1, 12))
_ENDS_LATER = re.compile(
    rf"\b(?:conclusao|formatura|termino|formacao|graduation|graduating|completion|class of)\b"
    rf"[^.;]{{0,12}}\b(?:{_LATER})\b"
)
_STILL_OPEN = re.compile(
    r"\b(?:19|20)\d\d\s*(?:[–—-]|a|ate|to)\s*"
    rf"(?:o momento|atual(?:mente)?|hoje|presente?|current|now|{_LATER})\b"
    r"|\bdesde (?:19|20)\d\d\b|\b\d{1,2}o (?:semestre|periodo)\b|\b\d(?:st|nd|rd|th) semester\b"
)
_NOT_BARE = frozenset(
    [
        "some", "algum", "alguma", "nocoes", "conhecimento", "conhecimentos", "tecnico", "tecnica",
        "curso", "cursos", "experiencia", "experience", "experienced", "knowledge",
    ]
)  # fmt: skip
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
        """The degree said here, unless it is only the name of where someone works or studies."""
        found = next((m for _, p in _DEGREES if (m := p.search(self.text))), None)
        if found is None:
            return 0
        before = self.text[: found.start()].rstrip()
        if _A_PLACE.search(before) and not _HOLDS_IT.search(before):
            return 0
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
    joins: list[str] = []  # what comes before each segment
    after_denial = False
    text = plain(line)
    start, join, group = 0, "", 0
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
                # "Pacote Office (Word, Excel) nível intermediário" speaks about all of them.
                for index in range(group if join == ")" else len(segments) - 1, len(segments)):
                    said = segments[index]
                    segments[index] = Segment(f"{said.text} {segment.text}", said.standing)
                continue
            segments.append(segment)
            joins.append(join)
            after_denial = after_denial or (
                segment.standing == "denied" and not _WITHOUT.fullmatch(segment.text)
            )
        if match is None:
            break
        if match["hard"]:
            after_denial = False
        start, join = match.end(), match.group(0).strip()
        if join == "(":
            group = max(len(segments) - 1, 0)
    segments = _share_level(segments, joins)
    still_open = _STILL_OPEN.search(text)
    # "Bacharelado (2015), analista, 2018 - atual": the open period is the job's.
    if still_open and not re.search(r"\b(?:19|20)\d\d\b", text[: still_open.start()]):
        segments = [
            Segment(item.text, "unfinished")
            if item.standing == "affirmed" and item.education and not _HOLDS_IT.search(item.text)
            else item
            for item in segments
        ]
    return Claim(line=line, segments=tuple(segments))


def _share_level(segments: list[Segment], joins: list[str]) -> list[Segment]:
    """ "Fluente em inglês e espanhol", "inglês e espanhol avançados": one level, said once."""
    shared = list(segments)
    for index, segment in enumerate(segments):
        words = tokenize(segment.text)
        plural = words[-1] if words and words[-1] in _SHARED_LEVELS else ""
        opening = _OPENS_WITH_LEVEL.match(segment.text)
        level = _SHARED_LEVELS.get(plural, "") or (opening["level"] if opening else "")
        step = -1 if plural else 1
        other = index + step
        while level and 0 <= other < len(segments):
            item, join = segments[other], joins[max(other, other - step)]
            said = set(tokenize(item.text.rpartition(":")[2]))  # "Designer: Photoshop e …"
            listed = join in {"e", "and"} or (join == "," and (said <= _LANGUAGES or bool(plural)))
            if not listed or item.levels or len(said) > 2 or said & _NOT_BARE:
                break
            shared[other] = Segment(f"{item.text} {level}", item.standing)
            other += step
    return shared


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
    if _NOT_FINISHED.search(piece) or _ENDS_LATER.search(piece):
        return [Segment(piece, "unfinished")]
    return [Segment(piece)]


def _says_nothing_alone(segment: Segment) -> bool:
    """A segment with only a level or a qualifier belongs to what was said before it."""
    text = _ENDS_LATER.sub(" ", _NOT_FINISHED.sub(" ", _DENIAL.sub(" ", segment.text)))
    words = [word for word in tokenize(text) if not word.isdigit()]
    if segment.standing == "affirmed":
        return bool(words) and all(word in LEVELS or word in {"nivel", "level"} for word in words)
    return all(word in _VERB_ONLY for word in words)


def _has_subject(text: str) -> bool:
    return any(word not in _VERB_ONLY for word in tokenize(text))


def _degree(text: str) -> int:
    return next((level for level, pattern in _DEGREES if pattern.search(text)), 0)


def _spell_code(match: re.Match[str]) -> str:
    name = re.sub(r"(?i)^nrs$", "NR", match["name"].replace("/", ""))
    catalogued = bool(re.fullmatch(_CATALOGUED, match["name"], re.IGNORECASE))
    first = match["first"]
    if not catalogued and (match["gap"] == "" or re.fullmatch(r"(?:19|20)\d\d", first)):
        return match.group(0)
    numbers = [first, *re.findall(r"\d+", match["more"])] if catalogued else [first]
    if catalogued:
        numbers = [str(int(number)) for number in numbers]  # NR-06 is NR-6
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
    "LIKELY_DEGREE",
    "Claim",
    "Segment",
    "accepts_unfinished",
    "education_asked",
    "is_strict_code",
    "plain",
    "read_claims",
]
