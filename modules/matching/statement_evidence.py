"""Compare a requirement written as a phrase with the lines of a resume.

Only words are compared, so the answer is modest: ``met`` needs every meaningful word in one line,
``partial`` says part of it is there, and what words cannot prove stays ``unknown``.

What changes the meaning of the words is read apart, in ``claims``: what the person denies, wishes
or has not finished, the number of a standard (NR-10 is not NR-35), the level of a language and the
level of a degree. When one of these does not hold, the words alone never make a requirement met.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from functools import lru_cache

from modules.core.terms import contains_term
from modules.core.text_utils import normalize_text, tokenize
from modules.matching.claims import (
    DURATION,
    EDUCATION_WORDS,
    LANGUAGE_SKILL,
    LEVELS,
    LIKELY_DEGREE,
    Claim,
    accepts_unfinished,
    education_asked,
    is_strict_code,
    plain,
    read_claims,
)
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
        "cursando",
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
# The same work, said by the thing, by the action or by who does it. Only one direction for people:
# a nurse has worked in nursing, but working in nursing does not make someone a nurse.
_WORK = {
    "atendimento": "atendi atender atendendo atendo atendia",
    "assentamento": "assentei assentar",
    "emissao": "emiti emitir emito emitindo emissoes",
    "vendas": "vendi vender vendendo",
    "solda": "soldagem soldei soldar",
    "limpeza": "limpei limpar",
    "gestao": "gerenciamento gerenciei gerenciar gerencio geri gerir",
    "instalacao": "instalei instalar",
    "organizacao": "organizei organizar",
    "elaboracao": "elaborei elaborar",
    "analise": "analisei analisar",
    "desenvolvimento": "desenvolvi desenvolver desenvolvo",
    "controle": "controlei controlar",
    "negociacao": "negociei negociar",
    "treinamento": "treinei treinar",
    "coordenacao": "coordenei coordenar",
    "supervisao": "supervisionei supervisionar",
    "planejamento": "planejei planejar",
    "conciliacao": "conciliei conciliar",
    "recrutamento": "recrutei recrutar",
    "operacao": "operei operar opero",
    "cobranca": "cobrei cobrar",
    "lancamento": "lancei lancar",
    "montagem": "montei montar",
    "pintura": "pintei pintar",
    "costura": "costurei costurar",
    "producao": "produzi produzir",
    "entrega": "entreguei entregar",
    "configuracao": "configurei configurar",
    "aplicacao": "apliquei aplicar",
    "preparo": "preparei preparar preparacao",
    "administration": "administered administering administer",
    "teaching": "taught teach",
    "management": "managed managing manage",
    "development": "developed developing develop",
    "maintenance": "maintained maintaining maintain",
    "analysis": "analyzed analysed analyzing analyze",
    "negotiation": "negotiated negotiating negotiate",
    "installation": "installed installing install",
    "coordination": "coordinated coordinating coordinate",
    "supervision": "supervised supervising supervise",
    "implementation": "implemented implementing implement",
    "sales": "sold selling sell",
    "delivery": "delivered delivering deliver",
    "operation": "operated operating operate",
    "inspection": "inspected inspecting inspect",
    "preparation": "prepared preparing prepare",
    "driving": "drove driven drive",
    "care": "cared caring",
}
_ACTIONS = {form: work for work, forms in _WORK.items() for form in forms.split()}
_SAME["garconete"] = "garcom"
_DONE_BY = {
    "vendas": "vendedor vendedora vendedores",
    "solda": "soldador soldadora",
    "operacao": "operador operadora",
    "instalacao": "instalador instaladora",
    "montagem": "montador montadora",
    "pintura": "pintor pintora",
    "costura": "costureiro costureira",
    "entrega": "entregador entregadora",
    "cozinha": "cozinheiro cozinheira",
    "enfermagem": "enfermeiro enfermeira",
    "pedagogia": "pedagogo pedagoga",
    "psicologia": "psicologo psicologa",
    "direito": "advogado advogada",
    "contabilidade": "contador contadora",  # but not "contador de histórias"
    "farmacia": "farmaceutico farmaceutica",
    "nutricao": "nutricionista",
    "fisioterapia": "fisioterapeuta",
    "engenharia": "engenheiro engenheira",
    "arquitetura": "arquiteto arquiteta",
}
_DOES = {person: work for work, people in _DONE_BY.items() for person in people.split()}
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


@dataclass(frozen=True, slots=True)
class _Need:
    """One alternative of a requirement: its words, and the levels that qualify them."""

    words: tuple[str, ...]
    level: int = 0
    education: int = 0
    unfinished_is_enough: bool = False


_RANK: dict[MatchStatus, int] = {
    "not_applicable": 0,
    "unknown": 0,
    "missing": 0,
    "partial": 1,
    "met": 2,
}
_LEVEL_UNCLEAR = "O nível aparece no currículo, mas não fica claro que é deste item. Confira."
_LEVEL_BELOW = "O nível que aparece no currículo é menor que o pedido."
_OTHER_DEGREE = "A área aparece, mas a formação encontrada é de outro nível."
_MAYBE_DEGREE = "Costuma ser curso superior ou vir depois de um, mas o currículo não diz."
_OTHER_WORD = "O currículo fala da atividade com outra palavra. Confira se é o mesmo trabalho."
_NO_DEGREE = "A área aparece, mas o currículo não diz o nível da formação."


def assess_statement(statement: str, lines: list[str]) -> StatementAssessment:
    """Assess one requirement against resume lines, quoting the line that supports it."""
    normalized = normalize_text(statement)
    if _PERSONAL.search(normalized):
        return StatementAssessment(
            "not_applicable", reason="Critério pessoal: não entra na avaliação."
        )
    needs = _needs(statement)
    claims = [read_claims(line) for line in lines if line.strip()]
    best = StatementAssessment("missing", missing=tuple(meaningful_words(statement)))
    for need in needs:
        found = _assess(need, claims)
        if _RANK[found.status] > _RANK[best.status] or (found.reason and not best.reason):
            best = found
    if best.status == "missing":
        for need in needs:
            contradicted = _best_words(need.words, claims, denied=True)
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
    if DURATION.search(normalized) and best.status == "met":
        return StatementAssessment(
            "partial",
            evidence=best.evidence,
            reason="O tema aparece, mas o tempo de experiência não é calculado. Confira as datas.",
        )
    return best


def is_qualified(statement: str) -> bool:
    """Tell whether a number, a level or a period says more than the name of the thing asked."""
    words = meaningful_words(statement)
    return bool(
        DURATION.search(normalize_text(statement))
        or education_asked(statement)
        or any(word in LEVELS or is_strict_code(word) for word in words)
    )


def only_not_affirmed(term: str, lines: list[str]) -> bool:
    """Tell whether every line that names ``term`` denies it, wishes it or has not finished it."""
    claims = [read_claims(line) for line in lines if contains_term(line, term)]
    return bool(claims) and not any(
        all(item.standing == "affirmed" for item in claim.segments)
        or contains_term(claim.affirmed, term)
        for claim in claims
    )


def _needs(statement: str) -> list[_Need]:
    unfinished = accepts_unfinished(statement)
    needs = [
        _Need(
            words=tuple(
                word
                for word in meaningful_words(piece)
                if word not in LEVELS and not (education_asked(piece) and word in EDUCATION_WORDS)
            ),
            level=max((LEVELS[w] for w in tokenize(plain(piece)) if w in LEVELS), default=0),
            education=education_asked(piece),
            unfinished_is_enough=unfinished,
        )
        for piece in _alternatives(statement)
    ]
    if len(needs) < 2:
        return needs
    # "Graduação em Administração ou Economia", "Inglês ou espanhol avançado".
    first, last = needs[0], needs[-1]
    return [
        replace(
            need,
            education=need.education or (first.education if first.words else 0),
            level=need.level or last.level or first.level,
        )
        for need in needs
    ]


def _assess(need: _Need, claims: list[Claim]) -> StatementAssessment:
    if need.education and not need.words:
        return _assess_degree(need, claims)
    best = _best_words(need.words, claims)
    if best.status != "met":
        return _with_unfinished(need, claims, best)
    results = [
        _qualified(need, claim)
        for claim in claims
        if all(_mentions(claim.affirmed, word) for word in need.words)
    ]
    best = max(results, key=lambda item: _RANK[item.status])
    if best.status == "met" and len(need.words) == 1 and not need.education:
        # "Produzi relatórios" is not "experiência em produção": one verb alone says too little.
        word = _root(need.words[0])
        if not any(word in _roots(claim.affirmed, actions=False) for claim in claims) and any(
            word in _roots(claim.affirmed) for claim in claims
        ):
            return StatementAssessment("partial", evidence=best.evidence, reason=_OTHER_WORD)
    return best if best.status == "met" else _with_unfinished(need, claims, best)


def _with_unfinished(
    need: _Need, claims: list[Claim], best: StatementAssessment
) -> StatementAssessment:
    """What is still being done, or is no longer valid, is shown but does not meet it."""
    for claim in claims:
        if not claim.unfinished or not all(_mentions(claim.stated, w) for w in need.words):
            continue
        whole = replace(claim, segments=claim.stated_segments)
        found = _qualified(need, whole, unfinished=True)
        if found.status != "met":
            continue
        if need.unfinished_is_enough:
            return found
        return StatementAssessment("partial", evidence=claim.line, reason=_unfinished(claim.line))
    return best


def _unfinished(line: str) -> str:
    return f"O currículo indica que ainda não está concluído ou válido: “{line}”."


def _qualified(need: _Need, claim: Claim, *, unfinished: bool = False) -> StatementAssessment:
    """The words are in the claim; check that the level said beside them is enough."""
    segments = claim.segments
    beside = [item for item in segments if all(_mentions(item.text, word) for word in need.words)]
    if need.education:
        degrees = [item.degree(unfinished=unfinished) for item in beside]
        degrees = [level for level in degrees if level]
        if not degrees:
            elsewhere = [item.degree(unfinished=unfinished) for item in segments if item.education]
            degrees = elsewhere if len(elsewhere) == 1 else []
        # A postgraduate course in an area does not say the first degree was in it too.
        accepted = [d for d in degrees if d == need.education or d > need.education != 4]
        if not accepted:
            if degrees and max(degrees) < need.education:
                return StatementAssessment("missing", missing=need.words, reason=_OTHER_DEGREE)
            reason = _OTHER_DEGREE if degrees else _NO_DEGREE
            return StatementAssessment("partial", evidence=claim.line, reason=reason)
    if need.level:
        said = [level for item in beside for level in item.levels]
        parts = [
            level
            for item in segments
            if item not in beside and LANGUAGE_SKILL.search(item.text)
            for level in item.levels
        ]
        if not said:
            reason = _LEVEL_UNCLEAR if any(item.levels for item in segments) else ""
            level = next(word for word, rank in LEVELS.items() if rank == need.level)
            return StatementAssessment(
                "partial", claim.line, missing=() if reason else (level,), reason=reason
            )
        if min([*said, *parts]) < need.level:
            reason = _LEVEL_UNCLEAR if max(said) >= need.level else _LEVEL_BELOW
            return StatementAssessment("partial", evidence=claim.line, reason=reason)
    return StatementAssessment("met", evidence=claim.line)


def _assess_degree(need: _Need, claims: list[Claim]) -> StatementAssessment:
    """ "Ensino superior completo" asks for a level alone; any finished one at least as high."""
    for unfinished in (False, True):
        for claim in claims:
            if not any(
                item.degree(unfinished=unfinished) >= need.education
                and not (need.education == 4 and LIKELY_DEGREE.search(item.text))
                for item in claim.segments
            ):
                continue
            if not unfinished or need.unfinished_is_enough:
                return StatementAssessment("met", evidence=claim.line)
            return StatementAssessment(
                "partial", evidence=claim.line, reason=_unfinished(claim.line)
            )
    if need.education == 4:
        for claim in claims:
            if any(
                item.standing == "affirmed" and LIKELY_DEGREE.search(item.text)
                for item in claim.segments
            ):
                return StatementAssessment("partial", evidence=claim.line, reason=_MAYBE_DEGREE)
    return StatementAssessment("missing")


def _best_words(
    words: tuple[str, ...], claims: list[Claim], *, denied: bool = False
) -> StatementAssessment:
    texts = [(claim.line, claim.denied if denied else claim.affirmed) for claim in claims]
    if not words or not texts:
        return StatementAssessment("missing", missing=words)
    best_line, best_missing = "", list(words)
    together: set[str] = set()
    for line, text in texts:
        missing = [word for word in words if not _mentions(text, word)]
        together.update(word for word in words if word not in missing)
        if len(missing) < len(best_missing):
            best_line, best_missing = line, missing
    if not best_missing:
        return StatementAssessment("met", evidence=best_line)
    if any(is_strict_code(word) and word not in together for word in words):
        return StatementAssessment("missing", missing=tuple(best_missing))
    if len(together) == len(words):
        return StatementAssessment(
            "partial",
            evidence=best_line,
            reason="As palavras aparecem em trechos diferentes do currículo. Confira o contexto.",
        )
    # "Gestão de estoque" is not half of "Gestão de pessoas".
    if len(best_missing) * 2 >= len(words):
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
    if accepts_unfinished(statement) and any(
        education_asked(piece) and set(meaningful_words(piece)) <= EDUCATION_WORDS
        for piece in pieces
    ):
        return [statement]  # "Superior completo ou cursando em Engenharia" is one degree.
    if len(pieces) < 2:
        return pieces or [statement]
    first = [word for word in meaningful_words(pieces[0]) if word not in EDUCATION_WORDS]
    head = first[0] if len(first) > 1 else ""
    return [pieces[0], *(f"{head} {piece}".strip() for piece in pieces[1:])]


def offers_alternatives(statement: str) -> bool:
    return bool(re.search(r"\s(?:ou|or)\s", statement, re.IGNORECASE))


def meaningful_words(text: str) -> list[str]:
    normalized = DURATION.sub(" ", plain(text))
    words = [_SAME.get(word, _ACTIONS.get(word, word)) for word in tokenize(normalized)]
    meaningful = [word for word in words if word not in _FILLER and not word.isdigit()]
    if not meaningful:  # "Superior completo", "Curso técnico": the filler is all there is.
        meaningful = [word for word in words if word in {"superior", "graduacao"}]
    return list(dict.fromkeys(meaningful))


def _mentions(text: str, word: str) -> bool:
    return _root(word) in _roots(text) or contains_term(text, word)


def mentions_all(text: str, phrase: str) -> bool:
    """Tell whether every meaningful word of ``phrase`` is in ``text``, plural and gender aside."""
    words = meaningful_words(phrase)
    readable = plain(text)
    return bool(words) and all(_mentions(readable, word) for word in words)


@lru_cache(maxsize=4096)
def _roots(text: str, *, actions: bool = True) -> frozenset[str]:
    words = tokenize(text)
    # "Assistente do advogado" is not the lawyer, and "contador de histórias" is not an accountant.
    done = [
        _DOES[word]
        for before, word, after in zip(["", *words], words, [*words[1:], ""], strict=False)
        if word in _DOES
        and before not in {"do", "da", "dos", "das", "ao", "of", "the"}
        and not (word.startswith("contador") and after == "de")
    ]
    if actions:
        done += [_ACTIONS[word] for word in words if word in _ACTIONS]
    return frozenset(_root(_SAME.get(word, word)) for word in [*words, *done])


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
    "is_qualified",
    "meaningful_words",
    "mentions_all",
    "offers_alternatives",
    "only_not_affirmed",
]
