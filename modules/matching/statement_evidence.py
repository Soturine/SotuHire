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
    accepts_limited,
    accepts_unfinished,
    denies_any,
    education_asked,
    is_people,
    is_strict_code,
    names_a_course,
    plain,
    read_claims,
    still_under_way,
    what_is_denied,
    without_a_catch,
)
from modules.matching.models import MatchStatus
from modules.matching.periods import length_said, months_asked
from modules.matching.plainly import is_the_subject, raises_a_doubt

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
        "anterior",
        "anteriores",
        "any",
        "background",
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
        "eh",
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
        "previous",
        "prior",
        "previo",
        "proficiency",
        "proficiencia",
        "proven",
        "related",
        "required",
        "segmento",
        "ser",
        "setor",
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
        "ability",
        "able",
        "capacidade",
        "hands",
        "professional",
        "proficient",
        "proficiente",
        "pratica",
        "pratico",
        "practical",
        "via",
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
    "contabeis": "contabilidade",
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
    "contabilidade": "contador contadora",
    "farmacia": "farmaceutico farmaceutica",
    "nutricao": "nutricionista",
    "fisioterapia": "fisioterapeuta",
    "engenharia": "engenheiro engenheira",
    "arquitetura": "arquiteto arquiteta",
    "desenvolvimento": "desenvolvedor desenvolvedora",
    "programacao": "programador programadora",
    "analise": "analista",
    "coordenacao": "coordenador coordenadora",
    "supervisao": "supervisor supervisora",
    "recepcao": "recepcionista",
    "docencia": "professor professora docente",
    "vigilancia": "vigilante",
    "jardinagem": "jardineiro jardineira",
    "management": "manager",
    "development": "developer",
    "analysis": "analyst",
    "engineering": "engineer",
    "accounting": "accountant",
    "teaching": "teacher",
    "nursing": "nurse",
    "programming": "programmer",
    "coordination": "coordinator",
    "supervision": "supervisor",
}
_DOES = {person: work for work, people in _DONE_BY.items() for person in people.split()}
# "Limpava", "vendia": the other times of a verb already listed by its infinitive.
_STEMS = {
    work: tuple(form[:-2] for form in forms.split() if re.fullmatch(r"\w{4,}[aei]r", form))
    for work, forms in _WORK.items()
}
# "Secretária de advogados", "notas para o contador": the role belongs to somebody else.
_BOSSES = frozenset(
    {"gerente", "diretor", "diretora", "coordenador", "coordenadora", "supervisor", "supervisora"}
    | {"chefe", "manager", "director", "coordinator"}
)
_SOMEONE_ELSES_ROLE = re.compile(
    r"(?<!cargo )(?<!funcao )(?<!experiencia )(?<!trabalho )(?<!atuacao )(?<!vaga )(?<!carreira )"
    r"(?<!formacao )(?<!curso )(?<!servico )(?<!anos )(?<!work )(?<!experience )"
    rf"\b(?:d[eoa]s?|para(?: [oa]s?)?|a[os]{{1,2}}|of(?: the| an?)?|for(?: the| an?)?|to(?: the| an?)?) "
    rf"(?:{'|'.join(sorted({*_DOES, *_BOSSES}, key=len, reverse=True))})s?\b"
    r"|\bcontador[ae]?s? de (?=historias?\b|causos\b|contos\b|piadas\b)"
)
# "Coordenei cinco analistas" is managing a team, whatever the job of the people is called.
_LEADS = re.compile(
    r"\b(?:coorden(?:ei|o|ava|ando|ar)|lider(?:ei|o|ava|ando|ar)|supervision(?:ei|o|ava|ando|ar)|"
    r"gerenci(?:ei|o|ava|ando|ar)|geri|gerir|chefi(?:ei|o|ava|ando|ar)|comand(?:ei|o|ava|ando|ar)|"
    r"managed|led|supervised|coordinated|managing|leading|supervising) "
    r"(?:(?:an?|the|o|os|as|uma?|de|of|com|with|\d+|"
    r"dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|two|three|four|five|six|seven|eight|"
    r"nine|ten|twelve|up to|ate|mais|over) )*(?P<whom>\w+)"
)
# Six people one trains are a team.
_TRAINS = re.compile(
    r"\b(?:trein(?:ei|o|ava|ando|amos)|capacit(?:ei|o|ava|ando|amos)|trained|coached|mentored|training) "
    r"(?:\w+ )?(?:\d{1,3}|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|two|three|four|five|six|"
    r"seven|eight|nine|ten|twelve) (?:nov[oa]s |new )?(?:pessoas|funcionari[oa]s|colaborador(?:es|as)|"
    r"colegas|people|employees|colleagues|staff|coworkers)\b"
)
# Nouns made from regular verbs. The bare endings ("compra") need a longer stem: "parto" is not
# "partia". Only forms the person writes about what they did count as the verb.
_ACTION_NOUN = re.compile(
    r"(?P<long>[a-z]{4,})(?:acao|icao|amento|imento|encia|ancia|anca|agem)|"
    r"(?P<short>[a-z]{5,})(?:as?|os?|es?)"
)
_VERB_ENDINGS = tuple(
    ["ava", "avamos", "ei", "amos", "ando", "ar", "ia", "iamos", "i", "imos", "emos", "endo"]
    + ["indo", "er", "ir"]
)
# "Assistia às aulas" is watching.
_NOT_THE_VERB = frozenset({"assistencia"})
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

_LEADING_PEOPLE = [
    "gestao",
    "lideranca",
    "management",
    "leadership",
    "equipe",
    "pessoas",
    "team",
    "people",
]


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
    limited_is_enough: bool = False
    practice: bool = False
    about_courses: bool = False
    kind: str = ""  # a degree asked by its name: teaching one is not the other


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
_LIMITED = "O currículo indica conhecimento limitado. Confira se basta para a vaga."
_ONLY_A_COURSE = "O currículo mostra um curso; a vaga pede experiência."
_THEIRS = "A linha fala de pessoas com quem você trabalhou. Confira se vale para você."
A_CATCH = (
    "A linha também fala em falta, plano, limite, exigência da vaga ou outra pessoa. "
    "Confira se vale para este item."
)
_ANOTHER_SUBJECT = (
    "As palavras aparecem, mas a frase não diz claramente que é experiência sua. Confira a linha."
)
_NO_DATES = "O tema aparece, mas a linha não diz por quanto tempo. Confira as datas."
_ABOUT_THE_TIME = "O tempo pode chegar ao pedido, mas faltam os meses para ter certeza. Confira."
_LESS_TIME = (
    "O tempo escrito nesta linha é menor que o pedido. Confira se outras experiências somam."
)
_ASKS_PRACTICE = re.compile(
    r"\b(?:experiencias?|vivencia|atuacao|pratica|experienced?|background|hands-on)\b"
)
_PROFESSIONAL = re.compile(r"\b(experiencia|atuacao|vivencia|experience) profissional\b")
# Said beside a certificate; the validity in the line is read apart, by its date.
_STILL_VALID = re.compile(
    r"\b(?:em dia|dentro d[ao] (?:validade|prazo)|na validade|in good standing|up to date)\b"
)
_VERSION_ASKED = re.compile(
    r"\b(?P<version>\d{1,2}(?:\.\d+)?)\s*(?:\+|ou (?:superior|mais recente|acima)|"
    r"or (?:higher|later|newer|above))(?! ?(?:anos?|mes|years?|months?))",
    re.IGNORECASE,
)
_OLD_VERSION = "O currículo fala de uma versão anterior à pedida. Confira se vale."
_A_STEP_BELOW = "O currículo fala de um cargo auxiliar ao pedido. Confira se vale."
_HELPS = r"(?:assistant|deputy|trainee|apprentice|aspiring|auxiliar|assistente|ajudante|aprendiz)"
_NO_DEGREE = "A área aparece, mas o currículo não diz o nível da formação."


def assess_statement(statement: str, lines: list[str]) -> StatementAssessment:
    """Assess one requirement against resume lines, quoting the line that supports it.

    "Met" carries the burden of proof: it has to stand on sentences with no catch in them. When it
    only stands on the others, the person is asked to look, whatever the words in common.
    """
    found = _assess_lines(statement, lines)
    if found.status != "met":
        return found
    enough = accepts_limited(statement) or accepts_unfinished(statement)
    words = meaningful_words(statement)
    plainly: dict[str, str] = {}
    for line in lines:
        if raises_a_doubt(line) or denies_any(
            line, lambda denied: any(_mentions(denied, word) for word in words)
        ):
            continue  # "a certified arborist does it; I am not certified"
        said = without_a_catch(line, about=statement, a_little_is_enough=enough)
        if said:
            plainly.setdefault(said, line)
    if _assess_lines(statement, list(plainly)).status != "met":
        return StatementAssessment("partial", evidence=found.evidence, reason=A_CATCH)
    for need in _needs(statement):
        about = [said for said in plainly if _says(said, need)]
        proven = _assess_lines(statement, about, [need])
        if proven.status == "met":
            if _older(statement, need, proven.evidence):
                evidence = plainly.get(proven.evidence, proven.evidence)
                return StatementAssessment("partial", evidence=evidence, reason=_OLD_VERSION)
            if (
                _assess_lines(
                    statement, [said for said in about if not _step_below(statement, said)], [need]
                ).status
                != "met"
            ):
                evidence = plainly.get(proven.evidence, proven.evidence)
                return StatementAssessment("partial", evidence=evidence, reason=_A_STEP_BELOW)
            against = _denied_elsewhere(need, lines)
            if against:
                reason = (
                    f"O currículo diz duas coisas. A outra linha: “{against}”. Confira qual vale."
                )
                evidence = plainly.get(proven.evidence, proven.evidence)
                return StatementAssessment("partial", evidence=evidence, reason=reason)
            return replace(proven, evidence=plainly.get(proven.evidence, proven.evidence))
    return StatementAssessment("partial", evidence=found.evidence, reason=_ANOTHER_SUBJECT)


def _older(statement: str, need: _Need, line: str) -> bool:
    """ "PHP 8 ou superior" is not "PHP 4"; a line with no version says nothing against it."""
    asked = _VERSION_ASKED.search(statement)
    if asked is None:
        return False
    said = [
        float(found)
        for word in need.words
        for found in re.findall(
            rf"\b{re.escape(word)} v?(\d{{1,2}}(?:\.\d+)?)\b", normalize_text(line)
        )
    ]
    return bool(said) and max(said) < float(asked["version"])


def _step_below(statement: str, line: str) -> bool:
    """ "Assistant store manager" is not a store manager yet, and helps to answer for one."""
    asked, said = normalize_text(statement), normalize_text(line)
    if re.search(rf"\b{_HELPS}\b", asked):
        return False
    return any(
        (word in _BOSSES or _A_PROFESSION.fullmatch(word))
        and word != "professor"
        and re.search(rf"\b{_HELPS} (?:\w+ ){{0,2}}{word}\b|\b{word}s? {_HELPS}\b", said)
        for word in meaningful_words(asked)
    )


def _denied_elsewhere(need: _Need, lines: list[str]) -> str:
    """The line that denies exactly what is asked: "Nunca usei Excel para macros" says less."""
    if not need.words:
        return ""
    asked = {_root(word) for word in need.words}
    for line in lines:
        for item in read_claims(line).segments:
            if item.standing != "denied":
                continue
            denied = what_is_denied(item.text)
            if not all(_mentions(denied, word) for word in need.words):
                continue
            if {_root(word) for word in meaningful_words(denied)} <= asked:
                return line
    return ""


_KINDS = {
    "bacharelado": re.compile(r"\bbacharel"),
    "licenciatura": re.compile(r"\blicenciad[oa]\b|\blicenciatura"),
    "tecnologo": re.compile(r"\btecnolog[oa] em\b"),
}


def _degree_kinds(text: str) -> set[str]:
    return {kind for kind, pattern in _KINDS.items() if pattern.search(plain(text))}


def _says(said: str, need: _Need) -> bool:
    parts = said.split(". ")
    unfinished_counts = need.unfinished_is_enough or need.education in {1, 2}
    # A code has its own number: "NR-35 vencida, NR-12 concluída" is read item by item.
    if not unfinished_counts and not any(map(is_strict_code, need.words)):
        # "Bacharelado em Enfermagem - UNIP, Conclusão: 12/2028"
        parts = [part for part in parts if not still_under_way(part)]
    if not need.words:
        return bool(parts)
    return any(is_the_subject(part, need.words, _mentions) for part in parts)


def _assess_lines(
    statement: str, lines: list[str], needs: list[_Need] | None = None
) -> StatementAssessment:
    normalized = normalize_text(statement)
    if _PERSONAL.search(normalized):
        return StatementAssessment(
            "not_applicable", reason="Critério pessoal: não entra na avaliação."
        )
    needs = needs or _needs(statement)
    claims = [read_claims(line) for line in lines if line.strip()]
    best = StatementAssessment("missing", missing=tuple(meaningful_words(statement)))
    for need in needs:
        found = _assess(need, claims)
        if _RANK[found.status] > _RANK[best.status] or (found.reason and not best.reason):
            best = found
    if best.status == "missing":
        for need in needs:
            contradicted = _best_words(need.words, [(c.line, c.denied) for c in claims])
            if contradicted.status in {"met", "partial"}:
                return StatementAssessment(
                    "missing",
                    missing=best.missing,
                    reason=f"O próprio currículo diz que não: “{contradicted.evidence}”.",
                    denied=True,
                )
        for need in needs:
            other = _best_words(need.words, [(c.line, c.others) for c in claims])
            if other.status == "met":
                return StatementAssessment(
                    "missing",
                    missing=best.missing,
                    reason=f"A linha fala de outra pessoa, não de você: “{other.evidence}”.",
                    denied=True,
                )
        for need in needs:
            theirs = _best_words(need.words, [(c.line, c.theirs) for c in claims])
            if theirs.status == "met":
                return StatementAssessment("partial", evidence=theirs.evidence, reason=_THEIRS)
        if _NOT_IN_WORDS.search(normalized):
            return StatementAssessment(
                "unknown", reason="Não dá para comprovar por palavras. Confirme você."
            )
        return _close_words(needs, claims) or best
    if DURATION.search(normalized) and best.status == "met":
        return _long_enough(needs, claims, best, months_asked(statement))
    return best


def _close_words(needs: list[_Need], claims: list[Claim]) -> StatementAssessment | None:
    """A line with words of the same family, for the person to say whether it is the same work."""
    for need in needs:
        if need.education or need.level or not need.words:
            continue
        for claim in claims:
            said = claim.affirmed
            if all(_mentions(said, word) or _in_the_family(said, word) for word in need.words):
                return StatementAssessment("partial", evidence=claim.line, reason=_OTHER_WORD)
    return None


def _long_enough(
    needs: list[_Need], claims: list[Claim], best: StatementAssessment, asked: int
) -> StatementAssessment:
    """Compare the time asked with the time the same line states; other lines may add to it."""
    proving = [
        claim
        for claim in claims
        if any(_assess(need, [claim]).status == "met" for need in needs if need.words)
    ]
    lengths = [(length_said(claim.line), claim) for claim in proving]
    known = [(length, claim) for length, claim in lengths if length is not None]
    if not asked or not known:
        return StatementAssessment("partial", evidence=best.evidence, reason=_NO_DATES)
    longest, claim = max(known, key=lambda item: item[0].least)
    if longest.least >= asked:
        return StatementAssessment("met", evidence=claim.line)
    if longest.most >= asked:
        return StatementAssessment("partial", evidence=claim.line, reason=_ABOUT_THE_TIME)
    return StatementAssessment("partial", evidence=claim.line, reason=_LESS_TIME)


def asks_practice(statement: str) -> bool:
    """ "Experiência com soldagem" asks for having done it; "Soldagem" does not say."""
    return bool(_ASKS_PRACTICE.search(normalize_text(statement)))


def is_qualified(statement: str) -> bool:
    """Tell whether a number, a level or a period says more than the name of the thing asked."""
    words = meaningful_words(statement)
    return bool(
        DURATION.search(normalize_text(statement))
        or education_asked(statement)
        or accepts_limited(statement)
        or any(word in LEVELS or is_strict_code(word) for word in words)
    )


def only_with_a_catch(term: str, lines: list[str]) -> bool:
    """Tell whether every line that names ``term`` also has something to look at twice."""
    named = [line for line in lines if contains_term(line, term)]
    return bool(named) and not any(_names_plainly(line, term) for line in named)


def _names_plainly(line: str, term: str) -> bool:
    said = "" if raises_a_doubt(line) else without_a_catch(line)
    words = tuple(tokenize(plain(term)))
    return contains_term(said, term) and any(
        is_the_subject(part, words, contains_term) for part in said.split(". ")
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
    limited = accepts_limited(statement)
    practice = asks_practice(statement)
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
            limited_is_enough=limited,
            practice=practice,
            about_courses=names_a_course(statement),
            kind=min(kinds) if len(kinds := _degree_kinds(statement)) == 1 else "",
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
    best = _best_words(need.words, [(claim.line, claim.affirmed) for claim in claims])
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
            word in _roots(claim.affirmed) or _did(claim.affirmed, need.words[0])
            for claim in claims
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
        if accepted and need.kind and _degree_kinds(claim.line) not in (set(), {need.kind}):
            return StatementAssessment("partial", evidence=claim.line, reason=_OTHER_DEGREE)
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
    elif beside and not need.limited_is_enough and all(item.limited for item in beside):
        return StatementAssessment("partial", evidence=claim.line, reason=_LIMITED)
    if need.practice and not need.about_courses and claim.only_a_course:
        return StatementAssessment("partial", evidence=claim.line, reason=_ONLY_A_COURSE)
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


def _best_words(words: tuple[str, ...], texts: list[tuple[str, str]]) -> StatementAssessment:
    """The line that says most of ``words``; ``texts`` pairs each line with the part that counts."""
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
    statement = _VERSION_ASKED.sub(" ", statement)  # "8 ou superior" offers no choice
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
    asked = _VERSION_ASKED.sub(" ", statement)
    return bool(re.search(r"\s(?:ou|or)\s", asked, re.IGNORECASE))


def meaningful_words(text: str) -> list[str]:
    normalized = _STILL_VALID.sub(" ", DURATION.sub(" ", plain(_VERSION_ASKED.sub(" ", text))))
    normalized = _PROFESSIONAL.sub(r"\1", normalized)
    words = [_SAME.get(word, _ACTIONS.get(word, word)) for word in tokenize(normalized)]
    meaningful = [word for word in words if word not in _FILLER and not word.isdigit()]
    if not meaningful:  # "Superior completo", "Curso técnico": the filler is all there is.
        meaningful = [word for word in words if word in {"superior", "graduacao"}]
    return list(dict.fromkeys(meaningful))


# "Taught English to a class of phlebotomists": a profession in the plural, after a preposition.
_OTHER_PEOPLE = re.compile(
    r"\b(?:d[eoa]s?|para|com|of|for|to|with|among)(?: \w+)? \w{4,}(?:ists|istas|eir[oa]s|cians|"
    r"[ld]ores|ers|ors|og[oa]s|eutas)\b"
)


def _mentions(text: str, word: str) -> bool:
    if _A_PROFESSION.fullmatch(word):
        text = _OTHER_PEOPLE.sub(" ", text)
    if word in _DOES or word in _DONE_BY or word in _BOSSES:
        text = _SOMEONE_ELSES_ROLE.sub(" ", text)
    return _root(word) in _roots(text) or _did(text, word) or contains_term(text, word)


def without_roles_of_others(text: str) -> str:
    """ "Assistente do advogado" loses the lawyer: that role belongs to somebody else."""
    return _SOMEONE_ELSES_ROLE.sub(" ", text)


# "Planejo as rotas": what I do today. "Contrato de trabalho" is a thing.
_I_DO = re.compile(r"(?:eu )?(?P<stem>[a-z]{4,})o (?!d[eoa]s?\b)\w")


def _did(text: str, work: str) -> bool:
    """ "Conferia cargas" says "conferência de cargas": the verb of a Portuguese noun of action."""
    verbs = _verb_stems(text)
    if any(stem in verbs for stem in _STEMS.get(work, ())):
        return True
    noun = _ACTION_NOUN.fullmatch(work)
    now = _I_DO.match(text)
    if noun and now and now["stem"] == noun["long"]:
        return True
    if noun is None or work in _NOT_THE_VERB:
        return False
    stem = noun["long"] or noun["short"]
    if work.endswith("aria") and re.search(rf"\b{work[:-4]}eir[oa]s?\b", text):
        return True  # who does "confeitaria" is a "confeiteira"
    return stem in verbs


@lru_cache(maxsize=4096)
def _verb_stems(text: str) -> frozenset[str]:
    """ "Fiscalizei" is "fiscaliz" and "ei", and could be "fiscalize" and "i": keep every reading."""
    return frozenset(
        token[: -len(ending)]
        for token in tokenize(text)
        for ending in _VERB_ENDINGS
        if token.endswith(ending) and len(token) >= len(ending) + 4
    )


# Who asks for "Contador" asks for the profession: "contabilidade" is not close enough.
_A_PROFESSION = re.compile(r"\w+(?:ists?|ist[ao]|eir[oa]|d[oe]ra?|tora?|nte|ogo|oga|ian)")


def _in_the_family(text: str, word: str) -> bool:
    """ "Hotel" and "hoteleiro", "refrigeração" and "refrigerista": close, not the same word."""
    if len(word) < 6 or is_strict_code(word) or word in _DOES or _A_PROFESSION.fullmatch(word):
        return False
    size = max(5, round(len(word) * 0.6))
    return any(
        len(token) > size and token[:size] == word[:size] and not token.endswith(_VERB_ENDINGS)
        for token in tokenize(text)
    )


def mentions_all(text: str, phrase: str) -> bool:
    """Tell whether every meaningful word of ``phrase`` is in ``text``, plural and gender aside."""
    words = meaningful_words(phrase)
    readable = plain(text)
    return bool(words) and all(_mentions(readable, word) for word in words)


@lru_cache(maxsize=4096)
def _roots(text: str, *, actions: bool = True) -> frozenset[str]:
    words = tokenize(text)
    if actions and any(is_people(found["whom"]) for found in _LEADS.finditer(text)):
        words = [*words, *_LEADING_PEOPLE]
    if _TRAINS.search(text):
        words = [*words, "equipe", "team"]
    # "Assistente do advogado" is not the lawyer.
    done = [
        _DOES[word]
        for before, word in zip(["", *words], words, strict=False)
        if word in _DOES and before not in {"do", "da", "dos", "das", "ao", "of", "the"}
    ]
    if actions:
        done += [_ACTIONS[word] for word in words if word in _ACTIONS]
    return frozenset(_root(_SAME.get(word, word)) for word in [*words, *done])


def _root(word: str) -> str:
    """Drop plural, gender and English verb endings: "created" and "creating" are one word."""
    if len(word) <= 3 or not word.isalpha():
        return word
    if len(word) > 5 and word.endswith(("ing", "ed")):
        stem = word.removesuffix("ing").removesuffix("ed")
        # "Planned" and "planning" are "plan"; "billing" and "processed" keep their double letter.
        return stem[:-1] if re.search(r"([bdgmnprt])\1$", stem) else stem
    for plural, singular in (("coes", "cao"), ("soes", "sao"), ("ais", "al"), ("ns", "m")):
        if word.endswith(plural):
            word = word[: -len(plural)] + singular
            break
    else:
        word = word.removesuffix("s")
    return word[:-1] if len(word) > 4 and word[-1] in "aoe" else word


__all__ = [
    "A_CATCH",
    "StatementAssessment",
    "asks_practice",
    "assess_statement",
    "is_qualified",
    "meaningful_words",
    "mentions_all",
    "offers_alternatives",
    "only_not_affirmed",
    "only_with_a_catch",
    "without_roles_of_others",
]
