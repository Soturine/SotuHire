"""Compare a requirement written as a phrase with the lines of a resume.

Only words are compared, so the answer is modest: ``met`` needs every meaningful word in one line,
``partial`` says part of it is there, and what words cannot prove stays ``unknown``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from modules.core.terms import contains_term
from modules.core.text_utils import normalize_text, tokenize
from modules.matching.models import MatchStatus

_FILLER = frozenset(
    [
        "a",
        "ao",
        "aos",
        "area",
        "areas",
        "afins",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "ativa",
        "ativo",
        "atuacao",
        "be",
        "bom",
        "boa",
        "bons",
        "boas",
        "com",
        "como",
        "completa",
        "completo",
        "comprovada",
        "comprovado",
        "conhecimento",
        "conhecimentos",
        "correlatas",
        "curso",
        "cursos",
        "da",
        "das",
        "de",
        "degree",
        "demonstrada",
        "desejavel",
        "do",
        "dominio",
        "dos",
        "e",
        "em",
        "equivalent",
        "equivalente",
        "equivalentes",
        "etc",
        "experience",
        "experiencia",
        "experiencias",
        "exigida",
        "expertise",
        "familiaridade",
        "familiarity",
        "for",
        "formacao",
        "forte",
        "good",
        "habilidade",
        "habilidades",
        "have",
        "in",
        "knowledge",
        "minima",
        "minimo",
        "na",
        "nas",
        "no",
        "nocoes",
        "nos",
        "o",
        "obrigatoria",
        "obrigatorio",
        "of",
        "on",
        "or",
        "os",
        "ou",
        "para",
        "pelo",
        "por",
        "previa",
        "previo",
        "proficiency",
        "proficiencia",
        "proven",
        "related",
        "required",
        "ser",
        "similar",
        "similares",
        "skill",
        "skills",
        "solid",
        "solida",
        "solidas",
        "solido",
        "solidos",
        "strong",
        "superior",
        "ter",
        "the",
        "to",
        "uma",
        "um",
        "using",
        "vivencia",
        "with",
    ]
)
_LEVELS = {
    "basico": 1,
    "basic": 1,
    "iniciante": 1,
    "beginner": 1,
    "intermediario": 2,
    "intermediate": 2,
    "avancado": 3,
    "advanced": 3,
    "fluente": 4,
    "fluencia": 4,
    "fluent": 4,
    "fluency": 4,
    "nativo": 5,
    "native": 5,
}
_SAME = {
    "bacharel": "graduacao",
    "bacharelado": "graduacao",
    "bachelor": "graduacao",
    "bachelors": "graduacao",
    "graduado": "graduacao",
    "graduada": "graduacao",
    "licenciatura": "graduacao",
    "tecnologo": "graduacao",
    "english": "ingles",
    "spanish": "espanhol",
    "certificado": "certificacao",
    "certified": "certification",
}
_DURATION = re.compile(
    r"\d+\s*\+?\s*(?:anos?|meses|years?|months?|yrs?)\b|\banos de\b|\byears of\b"
)
_DENIED = re.compile(
    r"\b(?:nao (?:tenho|possuo|tive|trabalhei|atuei|sei|domino|conheco)|sem (?:experiencia|vivencia|"
    r"conhecimento)|nunca|ainda nao|have (?:not|never)|never|no (?:experience|knowledge)|"
    r"(?:do|did) ?n[o'’]?t (?:have|know)|not familiar)\b"
)
_PERSONAL = re.compile(
    r"\b(?:idade|boa aparencia|sexo (?:masculino|feminino)|estado civil|solteir[oa]s?|casad[oa]s?|"
    r"sem filhos|gravid[ae]z?|nacionalidade|naturalidade|religiao|etnia|ate \d{2} anos|"
    r"entre \d{2} e \d{2} anos|marital status|good looking|age (?:between|under|limit)|"
    r"(?:male|female) (?:only|candidates?))\b"
)
_NOT_IN_WORDS = re.compile(
    r"\b(?:comunicacao|communication|proativ\w+|proactiv\w+|organizad[oa]|trabalh\w+ em equipe|"
    r"teamwork|team player|criativ\w+|creativ\w+|pontual\w*|resilien\w+|dinamic[oa]|motivad[oa]|"
    r"comprometid[oa]|comprometimento|vontade de aprender|willing\w*|self-starter|empatia|empathy|"
    r"disponibilidade|disponivel|availability|available|residir|morar|mudanca|relocat\w+|"
    r"viagens|viajar|travel)\b"
)


@dataclass(frozen=True, slots=True)
class StatementAssessment:
    status: MatchStatus
    evidence: str = ""
    missing: tuple[str, ...] = ()
    reason: str = ""
    denied: bool = False


def assess_statement(statement: str, lines: list[str]) -> StatementAssessment:
    """Assess one requirement against resume lines, quoting the line that supports it."""
    normalized = normalize_text(statement)
    if _PERSONAL.search(normalized):
        return StatementAssessment(
            "not_applicable", reason="Critério pessoal: não entra na avaliação."
        )
    denied = [line for line in lines if _DENIED.search(normalize_text(line))]
    usable = [line for line in lines if line.strip() and line not in denied]
    timed = bool(_DURATION.search(normalized))
    best = StatementAssessment("missing", missing=tuple(meaningful_words(statement)))
    for alternative in _alternatives(statement):
        found = _assess_words(meaningful_words(alternative), usable)
        if _RANK[found.status] > _RANK[best.status]:
            best = found
    if best.status == "missing":
        contradicted = _assess_words(meaningful_words(statement), denied)
        if contradicted.status in {"met", "partial"}:
            return StatementAssessment(
                "missing",
                missing=best.missing,
                reason=f"O próprio currículo diz que não: “{contradicted.evidence}”.",
                denied=True,
            )
        if _NOT_IN_WORDS.search(normalized):
            return StatementAssessment(
                "unknown", reason="Não dá para comprovar por palavras. Confirme você."
            )
        return best
    if timed and best.status == "met":
        return StatementAssessment(
            "partial",
            evidence=best.evidence,
            reason="O tema aparece, mas o tempo de experiência não é calculado. Confira as datas.",
        )
    return best


_RANK: dict[MatchStatus, int] = {
    "not_applicable": 0,
    "unknown": 0,
    "missing": 0,
    "partial": 1,
    "met": 2,
}


def _assess_words(words: list[str], lines: list[str]) -> StatementAssessment:
    if not words or not lines:
        return StatementAssessment("missing", missing=tuple(words))
    best_line, best_missing = "", words
    together: set[str] = set()
    for line in lines:
        missing = [word for word in words if not _mentions(line, word)]
        together.update(word for word in words if word not in missing)
        if len(missing) < len(best_missing):
            best_line, best_missing = line, missing
    if not best_missing:
        return StatementAssessment("met", evidence=best_line)
    if len(together) == len(words):
        return StatementAssessment(
            "partial",
            evidence=best_line,
            reason="As palavras aparecem em trechos diferentes do currículo. Confira o contexto.",
        )
    subject = [word for word in words if word not in _LEVELS]
    # "Gestão de estoque" is not half of "Gestão de pessoas".
    if sum(word in best_missing for word in subject) * 2 >= len(subject):
        return StatementAssessment("missing", missing=tuple(best_missing))
    return StatementAssessment("partial", evidence=best_line, missing=tuple(best_missing))


def _alternatives(statement: str) -> list[str]:
    """ "Zendesk ou Freshdesk": any one satisfies it, keeping the head of the first."""
    if not offers_alternatives(statement):
        return [statement]
    pieces = [
        piece
        for piece in re.split(r",\s*|\s+(?:ou|or)\s+", statement, flags=re.IGNORECASE)
        if meaningful_words(piece)
    ]
    if len(pieces) < 2:
        return pieces or [statement]
    first = meaningful_words(pieces[0])
    head = first[0] if len(first) > 1 else ""
    return [pieces[0], *(f"{head} {piece}".strip() for piece in pieces[1:])]


def offers_alternatives(statement: str) -> bool:
    return bool(re.search(r"\s(?:ou|or)\s", statement, re.IGNORECASE))


def meaningful_words(text: str) -> list[str]:
    normalized = _unify(text)
    normalized = _DURATION.sub(" ", normalized)
    words = [_SAME.get(word, word) for word in tokenize(normalized)]
    meaningful = [word for word in words if word not in _FILLER and not word.isdigit()]
    if not meaningful:  # "Superior completo", "Curso técnico": the filler is all there is.
        meaningful = [word for word in words if word in {"superior", "graduacao"}]
    return list(dict.fromkeys(meaningful))


def _mentions(line: str, word: str) -> bool:
    if word in _LEVELS:
        return any(level >= _LEVELS[word] for level in _line_levels(line))
    return _root(word) in _line_roots(line) or contains_term(line, word)


def _unify(text: str) -> str:
    normalized = re.sub(r"\bpos[ -]graduacao\b", "posgraduacao", normalize_text(text))
    return re.sub(r"['’]s?\b", "", normalized)


def mentions_all(text: str, phrase: str) -> bool:
    """Tell whether every meaningful word of ``phrase`` is in ``text``, plural and gender aside."""
    words = meaningful_words(phrase)
    return bool(words) and all(_mentions(text, word) for word in words)


@lru_cache(maxsize=2048)
def _line_roots(line: str) -> frozenset[str]:
    return frozenset(_root(_SAME.get(word, word)) for word in tokenize(_unify(line)))


@lru_cache(maxsize=2048)
def _line_levels(line: str) -> frozenset[int]:
    return frozenset(_LEVELS[word] for word in tokenize(line) if word in _LEVELS)


def _root(word: str) -> str:
    """Drop plural, gender and English verb endings: "created" and "creating" are one word."""
    if len(word) <= 3 or not word.isalpha():
        return word
    if len(word) > 5 and word.endswith(("ing", "ed")):
        return word.removesuffix("ing").removesuffix("ed")
    for plural, singular in (("coes", "cao"), ("soes", "sao"), ("ais", "al"), ("ns", "m")):
        if word.endswith(plural):
            word = word[: -len(plural)] + singular
            break
    else:
        word = word.removesuffix("s")
    return word[:-1] if len(word) > 4 and word[-1] in "aoe" else word


__all__ = [
    "StatementAssessment",
    "assess_statement",
    "meaningful_words",
    "mentions_all",
    "offers_alternatives",
]
