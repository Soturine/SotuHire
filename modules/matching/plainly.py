"""Which sentences prove something by their form, and what a heading or a next line says of them.

Listing every way to deny, plan or tell about others never ends. So the proof works the other way
round: a line proves what is asked when what is asked is the subject of a sentence whose form is
known ("Operei empilhadeira", "Auxiliar de logística, 2019 a 2022", "Excel avançado"). In any other
form ("Vendedor de equipamentos de solda") the words are there and the person is asked to look.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from datetime import date

from modules.core.text_utils import normalize_text, tokenize
from modules.matching.claims import EDUCATION_WORDS, LEVELS, is_strict_code, plain, points_back
from modules.parsers.resume_parser import SECTION_ALIASES

_BREAK = re.compile(r"[,;:()|•·/]|\s[–—-]\s|\s(?:e|and|&)\s")
_LIST = re.compile(r"\s*(?:,|/|e|and|&)\s*")


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


# What may stand between the start of the sentence and the thing it is about.
_AROUND = _words(
    "a ao aos o os as um uma uns umas de do da dos das em no na nos nas com por pela pelo pelas pelos "
    "para como e ou eu ja sou fui era ser estou atual atualmente hoje tambem principalmente "
    "the an of in on at with as for to i am was been my have has had and or also currently mainly "
    "experiencia experiencias vivencia atuacao conhecimento conhecimentos dominio pratica nocoes "
    "habilidade habilidades competencia competencias familiaridade proficiencia nivel area "
    "tenho possuo trabalho trabalhei trabalhando trabalhava atuo atuei atuando atuava "
    "responsavel encarregado rotina rotinas atividade atividades servico servicos processo processos "
    "tarefas funcao cargo profissional solida solido solidos ampla amplo boa boas bons bom bons otimo forte "
    "ferramenta ferramentas sistema sistemas linguagem linguagens idioma idiomas software softwares "
    "ha anos ano mes meses mais desde total "
    "experience experienced knowledge skill skills skilled proficient proficiency proven strong solid "
    "extensive good hands familiarity background expertise years year months month since over more than "
    "worked working work responsible full part time native completed held hold holds passed "
    "certified licensed registered active valid current "
    "registro inscricao inscrito inscrita carteira certificado certificada certificacao certificacoes "
    "curso cursos treinamento treinamentos capacitacao formacao formado formada diploma concluido "
    "concluida completo completa graduado graduada bacharel licenciado licenciada tecnologo tecnologa "
    "pos especialista mestre doutor doutora certificate certification course training degree "
    "bachelor bachelors master masters associate habilitacao habilitado habilitada ativo ativa "
    "valido valida licenciatura bacharelado graduacao posgraduacao mba tecnico tecnica cursando "
    "estudante norma normas auditoria auditor conheco domino sei uso falo leio know speak "
    "gestao controle analise elaboracao desenvolvimento operacao manutencao execucao aplicacao "
    "producao utilizacao preparo organizacao coordenacao supervisao emissao conferencia lancamento "
    "montagem instalacao realizacao management operation development maintenance "
    "use using programming fluent running praticas practices "
    # Things one makes with a tool: "Relatórios em Power BI", "Planilhas de Excel".
    "relatorio relatorios planilha planilhas consulta consultas painel paineis dashboard dashboards "
    "api apis script scripts projeto projetos aplicativo aplicativos app apps site sites automacao "
    "automacoes report reports spreadsheet spreadsheets query queries project projects"
)
# A job named by its area: "Auxiliar de logística", "Python developer".
_AROUND |= _words(
    "dois duas tres quatro cinco seis sete oito nove dez one two three four five six seven eight nine "
    "ten several varios varias muitos muitas many"
)
_ROLES = _words(
    "atendente cuidador cuidadora professor professora motorista mecanico mecanica eletricista "
    "educador educadora monitor monitora recreador recreadora "
    "auxiliar assistente ajudante analista tecnico tecnica operador operadora gerente "
    "coordenador coordenadora supervisor supervisora lider encarregada especialista consultor "
    "consultora desenvolvedor desenvolvedora programador programadora engenheiro engenheira "
    "agente chefe estagiario estagiaria aprendiz instrutor instrutora oficial mestre meio "
    "junior pleno senior developer engineer analyst assistant manager technician specialist "
    "operator coordinator lead consultant programmer administrator designer instructor officer "
    "helper clerk trainee worker nurse head chief representative aide attendant executive "
    "teacher tutor"
)
_DO_AR = [
    "oper",
    "trabalh",
    "atu",
    "execut",
    "realiz",
    "utiliz",
    "us",
    "aplic",
    "prepar",
    "organiz",
    "control",
    "analis",
    "administr",
    "gerenci",
    "coorden",
    "lider",
    "supervision",
    "elabor",
    "implement",
    "implant",
    "instal",
    "configur",
    "mont",
    "repar",
    "consert",
    "limp",
    "cozinh",
    "entreg",
    "separ",
    "fech",
    "lanc",
    "calcul",
    "process",
    "negoci",
    "prest",
    "aliment",
    "digit",
    "cadastr",
    "registr",
    "arquiv",
    "agend",
    "program",
    "test",
    "projet",
    "desenh",
    "fabric",
    "cort",
    "pint",
    "cost",
    "ministr",
    "lecion",
    "planej",
    "monitor",
    "fiscaliz",
    "inspecion",
    "audit",
    "cuid",
    "cri",
    "automatiz",
    "levant",
    "assent",
    "sold",
    "moderniz",
    "document",
    "integr",
    "public",
]
_DO_ER = (
    "desenvolv atend receb escrev faz conduz produz abr confer emit dirig corrig redig ger serv"
)
_DOES_PT = re.compile(
    rf"(?:{'|'.join(_DO_AR)})(?:o|ei|ava|avamos|amos|ando|ou)"
    rf"|(?:{'|'.join(_DO_ER.split())})(?:o|i|ia|iamos|imos|emos|endo|indo|eu|iu)"
    r"|faco|fiz|conduzo|conferi|dirijo|dirigi|corrijo|mantive|mantenho|mantinha|dou|dei"
    r"|conheco|domino|sei|falo"
)
_DOES_EN = re.compile(
    r"(?:manag|operat|us|driv|writ|produc|prepar|organiz|coordinat|supervis|handl|creat|analyz|"
    r"migrat|integrat|deploy|provid|serv|clos|mak|tak|tun|automat|execut|configur|schedul|calculat|leas|calibrat)(?:e|es|ed|ing)"
    r"|(?:process|perform|develop|maintain|administer|cook|clean|repair|install|test|teach|train|"
    r"deliver|implement|conduct|build|design|run|lead|plan|do|keep|load|assembl|inspect|review|answer|"
    r"document|support|ship|deploy)(?:s|es|ed|ing)?"
    r"|built|ran|led|drove|driven|wrote|made|taught|kept|did|planned|planning|running|speak|spoke|shipped|know"
)
_WITH_IT = _words("no na nos nas em com usando utilizando in with using on via through to")
# Who teaches it, or guides who studies it, knows it.
_TEACHES = re.compile(
    r"dei|dou|ministr\w+|lecion\w+|ensin\w+|orient(?:ei|o|ava|ando)|instrutor\w*|professor\w*|"
    r"monitora?|tutora?|taught|teach\w*|instructor|teacher|trainer|tutored"
)
# "Fisioterapeuta com CREFITO ativo": the person is named by the job.
_A_JOB = re.compile(
    r"\w+(?:eir[oa]|ista|eut[ao]|log[oa]|or|ora|ic[oa]|nte|ari[oa]|iatra|ado|ada|er|ian)"
)
_RUNS_ON = _words(  # what may follow the thing in English without making it part of another name
    "online desktop server cloud studio enterprise in on at of for from with to by as and or "
    "using since during through via over across per is was the a an certified certification "
    "certificate license licence experience skills proficiency level app apps application "
    "applications project projects code codebase system systems service services api apis "
    "pipeline pipelines website websites query queries report reports dashboard dashboards "
    "model models script scripts component components database databases integration "
    "integrations platform platforms tool tools environment environments development "
    "programming modeling fluent advanced intermediate basic active valid current yes sim"
)
_PORTUGUESE = re.compile(
    r"\b(?:de|da|do|das|dos|em|no|na|nos|nas|com|para|por|pela|pelo|uma?|ao|ate|ha|os?|as|todos?|todas?)\b"
)
_ENGLISH = re.compile(r"\b(?:the|of|for|with|and|to|in|at|from|by|on|an|my|as)\b")
# A licence or a certificate is held or it is not: nothing else may be said around it.
_STATUS = _words(
    "ativo ativa ativos ativas validos validas regular regularizado definitivo definitiva "
    "valido valida vigente em dia no na de da do ate desde numero nr n no categoria categorias "
    "cat tipo classe ear remunerada atividade atualizado atualizada renovado renovada "
    "reciclagem completo completa concluido concluida emitido emitida obtido obtida com carga "
    "horaria horas hora h anuidade secao regiao pleno plena sim estado active valid current "
    "until through license licence licensed registered number certified certification "
    "certificate card completed obtained passed yes state class level nivel new sp rj mg rs pr "
    "sc ba pe ce go df es mt ms pa am pb rn al se pi ma to ro ac ap rr janeiro fevereiro marco "
    "abril maio junho julho agosto setembro outubro novembro dezembro january february march "
    "april may june july august september october november december jan fev mar abr mai jun jul "
    "ago set out nov dez feb apr aug sep oct dec for two three years year anos dois tres cinco "
    "trabalho altura"
)
_CREDENTIAL = re.compile(
    r"\b(?:oab|crea|crm|crmv|coren|crefito|crf|cro|crp|crc|cra|cress|crn|cref|cau|creci|crbm|crq|crtr|"
    r"susep|mte|drt|cnh|registros?|licen[cs]as?|licensed?|licence|carteira|certifica\w+|certified|"
    r"cfa|cpa|pmp|acls|bls)\b"
)

# "Quero aprender", "Certificações vencidas", "Referências": it is said of every item below.
_TROUBLED = re.compile(
    r"\b(?:quero|gostaria|pretend\w+|objetiv\w+|objectives?|metas?|goals?|proxim\w+|next|futur\w+|"
    r"interess\w+|interests?|referencias?|references?|vencid\w+|expirad\w+|expired|lapsed|andamento|"
    r"cursando|progress|learn\w*|aprend(?:er|endo)|estudando|studying|planej\w+|planned|planning|"
    r"desej\w+|wish\w*|pendentes?|pending|nao|not|never|nunca|sem|without|faltam?|falta|missing|"
    r"incomplet\w+|trancad\w+|(?:have|has|with) no|a (?:fazer|aprender|melhorar|desenvolver)|to (?:learn|improve)|"
    r"improve|melhorar|gaps?|ainda|yet|cancelad\w+|antig[oa]s? (?:registros?|licencas?)|busca|"
    r"procuro|busco|seeking|looking|quem|pessoas|people|contatos?|contacts?|clientes?|clients?|"
    r"customers?|produtos?|products?|fornecedores|suppliers|vagas?|application|applying|candidatura|"
    r"position applied|cargo pretendido)\b"
)
_LABELLED = re.compile(rf"^(?:{_TROUBLED.pattern}|(?:\w+ ){{1,3}}{_TROUBLED.pattern})[^:]*:")
_ASKED_FOR = re.compile(r"^(?:requisitos?|requirements?|exigencias?)\b[^:]{0,24}:")
_SEEKS = re.compile(
    r"\b(?:em busca d\w+|a procura d\w+|(?:primeira|nova) oportunidade|primeiro emprego|seeking|"
    r"looking for|objetivo profissional|candidat\w+ (?:a|ao|for|to)|candidate for|"
    r"pedido de (?:registro|inscricao|licenca)|protocolad[oa]|(?:em|sob) analise(?! d)|under review|"
    r"aguard\w+|awaiting|waiting for|solicit(?:ei|ado|ada)|applied for|em tramite|tramitando|"
    r"matricula (?:cancel|tranc|suspen)\w+|pendentes?|pending|provisori[oa]s?|temporary|baixad[oa]|cassad[oa]|revoked|inscrit[oa] n[oa] "
    r"(?:prova|exame)|\d+[ao] fase|antes d[eo] inici\w+|contato rapido)\b"
)
# A box left empty, or a template nobody filled in: "[Nome da empresa]".
_UNMARKED = re.compile(r"[☐✘✗✕❌×□]|\[\s*\]|\(\s{1,3}\)|\[[^\]]*[^\W\d_]+[ :][^\]]*\]")
# The answer of a table or of a form: "Tableau, 0", "Ponte rolante: Não".
_ANSWERS_NO = re.compile(
    # "Excel 4 | Power BI 0" is a grade the person gave to herself.
    r"[^\W\d] 0\s*(?:[|;,)]|$)|(?:[,:|;–—-]\s*|\s{2,})(?:0|zero|nao|no|none|nenhum\w*|nada|n/a|never|nunca)\s*(?:[.;!)]|$)"
)
_NEXT_YEARS = "|".join(str(date.today().year + years) for years in range(1, 12))
_STARTS_LATER = re.compile(
    rf"\b(?:inicio|inicia\w*|comeca\w*|comeco|starts?|starting|begins?|beginning|a partir de|from|"
    rf"turma|previst\w+|marcad\w+|agendad\w+)\b[^.;]{{0,24}}\b(?:{_NEXT_YEARS})\b"
)
_VALID_UNTIL = re.compile(
    r"\b(?:val\w+|venc\w+|venceu|expir\w+|ativ[oa]s?|active|good|certified)\b[ :,.(-]*"
    r"(?:(?:ate|em|until|through|till|thru|on|in|to|de|desde|for|a)\b[ :]*)*"
    r"(?:(?:\d{1,2}|[a-z]{3,9})[/ .-](?:de )?){0,2}(?P<year>(?:19|20)\d\d)\b"
)
_MONTH = re.compile(r"\b(0?[1-9]|1[0-2])[/.-](?:19|20)\d\d\b")

_STATUS_LINE = re.compile(
    r"^(?:conclus\w+|conclui\w*|previs\w+|termino|situacao|status|formatura|validade|vencimento|"
    r"valid[oa]? (?:ate|until|through)|vence\w*|expir\w+|expected|anticipated|graduation|graduating|"
    r"nivel|level|cursando|em andamento|in progress|trancad[oa]|incomplet[oa]|interrompid[oa]|"
    r"withdrew|dropped|left (?:before|after|without)|quit|renewal|renovacao|resultado|result|exame|"
    r"exam|inicio|start(?:s|ed)?|carga horaria|abandon\w+|desisti\w*|tranquei|suspens\w+|suspended|"
    r"cancel\w+|revoked|cassad[oa]|matricula|enrol\w+|issued|emitid[oa]|"
    r"(?:licen[cs]e|course|curso|registro|inscricao) status)\b"
)
_ANSWER = re.compile(r"^(?:sim|nao|yes|no|nenhuma?|none|0|n/a)\W*$")
_DATE = (
    r"(?:(?:\d{1,2}[/.])?\d{1,2}[/.]|(?:[a-z]{3,9}\.?(?: de|,)? )|(?:early|late|fall|spring|summer|"
    r"winter) )?(?:19|20)\d\d"
)
_ONLY_DATES = re.compile(
    rf"^\W*(?:de |from )?{_DATE}(?:\s*(?:-|–|—|a|ate|to|until)\s*(?:{_DATE}|[a-z ]{{3,12}}))?\W*$"
)
_BULLET = re.compile(r"^\s*(?:[*•·●▪◦➢✓–—-]\s*|\d{1,2}[.)]\s+)\S")
_TITLES = frozenset(normalize_text(name) for names in SECTION_ALIASES.values() for name in names)


def in_context(lines: Sequence[str]) -> list[str]:
    """Each line with what its heading or the next line says of it, when that changes the meaning.

    "Quero aprender" over "- Docker" reads "Quero aprender: Docker"; "Conclusão: 12/2028" under a
    course joins the course. Every other line comes back as it is, without its bullet.
    """
    read: list[str] = []
    heading, under, blank, entry = "", 0, True, 0
    for raw in lines:
        line = raw.strip(" \t*•·–—-")
        if not line:
            blank, entry = True, len(read)
            continue
        text = normalize_text(line)
        bulleted = bool(_BULLET.match(raw))
        if read and not blank and (_says_of_the_line_above(text) or points_back(line)):
            alone = bulleted or entry >= len(read) or _ANSWER.match(text)
            first = len(read) - 1 if alone else max(entry, len(read) - 2)
            read[first:] = [f"{above}, {line}" for above in read[first:]]
            continue
        title = not bulleted and _is_title(text, starts=blank and (not heading or under > 0))
        if title:
            troubled = _TROUBLED.search(text) and normalize_text(line).rstrip(": ") not in _PLAIN
            heading, under = (line.rstrip(" :") if troubled else ""), 0
            read.append(line)
            # "Técnico em Enfermagem" alone may be a title or what the next lines speak about.
            named = text.rstrip(": ") in _TITLES or text.endswith(":")
            entry = len(read) if named else len(read) - 1
        else:
            read.append(f"{heading}: {line}" if heading else line)
            under += 1
        blank = False
    return read


_PLAIN = frozenset({"idiomas e interesses"})


def _is_title(text: str, *, starts: bool) -> bool:
    label = text.rstrip(": ")
    if label in _TITLES or text.endswith(":"):
        return True
    if len(label.split()) > 6 or re.search(r"\d|[.;,]", label):
        return False
    return starts or bool(re.match(rf"^(?:\w+ ){{0,2}}{_TROUBLED.pattern}", label) and starts)


def _says_of_the_line_above(text: str) -> bool:
    if _STATUS_LINE.search(text) and len(text.split()) <= 8:
        return True
    words = tokenize(text)
    return bool(
        _ONLY_DATES.match(text)
        or _ANSWER.match(text)
        or (words and all(word in LEVELS for word in words))
    )


def raises_a_doubt(text: str) -> bool:
    """An unticked box, a label that is a wish, a request still open or a validity in the past."""
    said = normalize_text(text)
    return bool(
        _UNMARKED.search(text)
        or _ANSWERS_NO.search(said)
        or _STARTS_LATER.search(said)
        or _LABELLED.search(said)
        or _ASKED_FOR.search(said)
        or _SEEKS.search(said)
        or no_longer_valid(said)
    )


def no_longer_valid(text: str, *, today: date | None = None) -> bool:
    """ "Válida até 12/2023" is not valid today."""
    now = today or date.today()
    for match in _VALID_UNTIL.finditer(normalize_text(text)):
        if not re.search(
            r"\b(?:ate|until|through|till|thru|to|validade|venc\w*|expir\w*|em)\b", match[0]
        ):
            continue
        month = _MONTH.search(match[0])
        if (int(match["year"]), int(month[1]) if month else 12) < (now.year, now.month):
            return True
    return False


def is_the_subject(
    sentence: str, words: Sequence[str], mentions: Callable[[str, str], bool]
) -> bool:
    """Tell whether ``words`` are what the sentence is about, in a form that says "I have this"."""
    text = plain(sentence)
    pieces: list[tuple[str, str]] = []  # what comes before the piece, and the piece
    start, join = 0, ""
    for match in [*_BREAK.finditer(text), None]:
        piece = text[start : match.start()] if match else text[start:]
        if piece.strip():
            pieces.append((join, piece.strip()))
            join = ""
        if match:
            start, join = match.end(), join + match.group(0)
    holding = [i for i, (_, piece) in enumerate(pieces) if any(mentions(piece, w) for w in words)]
    credential = bool(_CREDENTIAL.search(" ".join(words))) or any(map(is_strict_code, words))
    for index in holding:
        piece = pieces[index][1]
        if all(mentions(piece, word) for word in words):
            if credential:
                if _held(piece, words, mentions):
                    return True
            elif _leads(pieces, index, words, mentions):
                return True
    if any(all(mentions(pieces[i][1], word) for word in words) for i in holding):
        return False
    # "Vendas internas e externas": the words are shared by the items of one list.
    together = " ".join(pieces[index][1] for index in holding)
    first = holding[0] if holding else 0
    listed = all(
        _LIST.fullmatch(pieces[i][0]) or pieces[i][0].strip() in "(–—-:" for i in holding[1:]
    )
    return (
        bool(holding)
        and all(mentions(together, word) for word in words)
        and listed
        and holding[-1] - first < 6
        and _leads(pieces, first, words, mentions)
    )


def _leads(
    pieces: list[tuple[str, str]],
    index: int,
    words: Sequence[str],
    mentions: Callable[[str, str], bool],
) -> bool:
    piece = pieces[index][1]
    tokens = tokenize(piece)
    at = [i for i, token in enumerate(tokens) if any(mentions(token, word) for word in words)]
    if not at:
        # "Led a team of 12 nurses" says it as a whole: a first verb or role is enough.
        first = next((token for token in tokens if token not in _AROUND), "")
        return bool(first) and (_does(first) or first in _ROLES)
    if not _may_precede(tokens[: at[0]]):
        return False
    inside = [token for i, token in enumerate(tokens[at[0] : at[-1]], at[0]) if i not in at]
    if any(token in {"que", "who", "that", "which", "quem", "menos", "para"} for token in inside):
        return False
    if (
        at[0] == 0
        and index
        and _LIST.fullmatch(pieces[index - 1 + 1][0])
        and not _starts_a_list(pieces, index)
    ):
        return False
    after = tokens[at[-1] + 1 :]
    if after and (after[0] in _BEING or _IT_DID.fullmatch(after[0])) and not _said_of_me(after[1:]):
        return False
    if not after or _PORTUGUESE.search(piece):
        return True
    if _does(tokens[at[0]]):
        return True  # "Drove a delivery van": the verb is part of what is asked
    ok = after[0] in _RUNS_ON or after[0] in _ROLES or after[0] in LEVELS or after[0].isdigit()
    return ok or not _ENGLISH.search(piece) and not _DOES_EN.fullmatch(tokens[0])


# "Docker é essencial na área" is about Docker. "Docker é o que mais uso" is about the person.
_BEING = _words(
    "eh sao foi foram era eram sera serao seria seriam is are was were be been being became "
    "continua permanece parece virou esta estao estava estavam fica ficam"
)
_IT_DID = re.compile(r"\w{3,}(?:ou|eu|iu)")  # "O SAP entrou na usina em 2021"
_MINE = _words("meu minha meus minhas my mine")
_WHAT_I_USE = _words(
    "principal principais forte fortes especialidade main primary strongest strong specialty "
    "ferramenta ferramentas linguagem linguagens area rotina profissao trabalho tool language job daily diaria diario"
)
_NOT_MINE = _words(
    "proximo proxima next meta objetivo sonho goal dream desafio challenge fora longe outside "
    "beyond least"
)


def _said_of_me(said: list[str]) -> bool:
    """What follows "is": a level, what I do with it, or that it is my main tool."""
    if any(token in _NOT_MINE for token in said):
        return False
    if said and all(token in LEVELS or token in {"nivel", "level", "de", "o"} for token in said):
        return True
    mine = any(token in _MINE for token in said) and any(token in _WHAT_I_USE for token in said)
    return mine or any(_does(token) and token not in {"do", "does", "did"} for token in said)


_NOT_ONE_PERSON = _words(
    "empresa equipe time loja grupo agencia escritorio consultoria pessoas profissionais fornecedor "
    "parceiros company team firm agency group store shop office people staff vendor partners busca"
)
# "Logistics analyst with experience in": a job, and the experience of who has it.
_A_JOB_WITH = re.compile(
    r"(?P<job>\w+)(?: \w+){0,4} (?:com|with) (?:\w+ ){0,4}(?:experiencia|vivencia|atuacao|dominio|"
    r"conhecimentos?|experience|background|expertise)(?: \w+)? (?:em|no|na|nos|nas|com|de|in|with|of|on)"
)


def _may_precede(before: list[str]) -> bool:
    named = _A_JOB_WITH.fullmatch(" ".join(before))
    if named and not _does(named["job"]) and not re.search(r"(?:ed|ei|ou|ava|amos)$", named["job"]):
        words = before[: before.index("com" if "com" in before else "with")]
        if any(word in _ROLES or _A_JOB.fullmatch(word) for word in words):
            return True
        if len(words) == 1 and words[0] not in _NOT_ONE_PERSON:
            return True
    if before in (["meu"], ["minha"]):
        return True  # "Meu inglês é avançado"
    if _opens(before) or before and _TEACHES.fullmatch(before[0]):
        return True
    if (
        len(before) > 1
        and before[-1] in _WITH_IT
        and before[-2].startswith(("speciali", "especiali"))
    ):
        return True  # "Learning specialist in onboarding"
    # "Atendi chamados no Freshdesk": something was done, with the thing asked.
    return bool(before) and _does(before[0]) and before[-1] in _WITH_IT


def _opens(tokens: list[str]) -> bool:
    return all(
        token in _AROUND
        or token in _ROLES
        or token in LEVELS
        or token in EDUCATION_WORDS
        or token.isdigit()
        or _does(token)
        for token in tokens
    )


def _does(token: str) -> bool:
    return bool(_DOES_PT.fullmatch(token) or _DOES_EN.fullmatch(token))


def _starts_a_list(pieces: list[tuple[str, str]], index: int) -> bool:
    """ "Vendi tintas, solda e lixas": an item is under the verb that opens the list."""
    for before in range(index - 1, -1, -1):
        join, piece = pieces[before]
        if before and _LIST.fullmatch(join):
            continue
        tokens = tokenize(piece)
        return _opens(tokens[:1]) or not re.search(
            r"(?:ei|ava|ndo|ed)$|^(?:vendi|vendo|vi|assisti|sold|saw|bought)$",
            tokens[0] if tokens else "",
        )
    return True


def _held(piece: str, words: Sequence[str], mentions: Callable[[str, str], bool]) -> bool:
    """A licence, a registration or a certificate: only its number, state and dates around it."""
    tokens = tokenize(piece)
    at = [i for i, token in enumerate(tokens) if any(mentions(token, word) for word in words)]
    if not at:
        return False
    before, after = tokens[: at[0]], tokens[at[-1] + 1 :]
    if (
        before
        and before[-1] in {"com", "with"}
        and (before[0] in _ROLES or _A_JOB.fullmatch(before[0]))
    ):
        before = []
    if "certified" in piece and not before:
        return True  # "AWS Certified Solutions Architect"
    return _opens(before) and all(
        token in _STATUS
        or any(char.isdigit() for char in token)
        or token in LEVELS
        or is_strict_code(token)
        or len(token) <= 3  # a state, or the class of a registration: "COREN-SP 123-TE"
        for token in after
    )


__all__ = ["in_context", "is_the_subject", "no_longer_valid", "raises_a_doubt"]
