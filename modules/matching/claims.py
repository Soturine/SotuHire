"""What a line really claims: which parts are affirmed, denied, wished, not finished or not hers.

"Nunca usei SAP" names SAP and proves the opposite; "Superior incompleto" names a degree nobody has
yet. A line is cut into segments and each one keeps its standing, so a denial never erases the rest
of the line and a qualifier never travels to a neighbour ("inglês básico, espanhol avançado").
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from typing import Literal

from modules.core.text_utils import normalize_text, tokenize

# ``other`` is said about somebody else; ``theirs`` about people the person worked with, which may
# or may not include the person.
Standing = Literal["affirmed", "unfinished", "unsure", "theirs", "other", "denied"]


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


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
    (6, re.compile(r"\b(?:mestrado|mestre em|master(?:s)? (?:degree|in|of)|m\.?sc|m[as] in)\b")),
    (5, re.compile(r"\b(?:posgraduacao|especializacao|mba|postgraduate|lato sensu)\b")),
    (
        4,
        re.compile(
            r"\b(?:(?:ensino|nivel|curso|formacao|diploma) superior|graduacao|graduad[oa]|"
            r"superior (?:completo|incompleto|concluido|cursando|em|de)|bachare\w*|licenciatura|"
            r"licenciad[oa] em|tecnolog[oa] em|bachelors?|undergraduate|"
            r"(?:college|university) degree|(?<!associate )degree in)\b|\bsuperior$|"
            r"\bb\.? ?(?:s|a|sc|eng|ed)\.? in\b|"
            r"\bformad[oa] (?:em [\w ]{3,40} )?(?:pela|pelo|na|no) (?:faculdade|universidade|centro|"
            r"puc\w*|usp|unesp|unicamp|uni\w+|uf\w+)\b"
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
_IS = re.compile(r"(?<!\w)[ÉéÈè](?!\w)")
_SHORT_DEGREE = re.compile(
    r"(?<![\w.])([BM])\. ?(S|A|Sc|Ed|Eng)\.(?=[ ,]|$)"
)  # "B.S. in Computer Science"
_DEGREE_AREA = {"Ed": " Education", "Eng": " Engineering"}
# "CNH E c/ EAR", "curso p/ operador"
_SHORT_WORDS = [
    (re.compile(rf"(?<![\w/]){short}/ ?(?=\w)", re.I), long)
    for short, long in (("c", "com "), ("p", "para "), ("s", "sem "))
]
# In Brazil a "Tecnologia em ..." taken at a college is the degree of a "tecnólogo".
_TECHNOLOGIST = re.compile(
    r"(?:^|(?<=[-*•] ))(?:curso superior (?:de|em) tecnologia em |tecnologia em "
    r"(?=.{3,60}\b(?:faculdade|universidade|centro universit[áa]rio|fatec|instituto federal|"
    r"uni[a-z]{2,}|puc)\b))",
    re.I,
)
_ALL_BUT = re.compile(
    r"\b((?:every|all|any)(?:thing|one|where)?(?: \w+){0,3}) but(?! (?:also|not|only|i|we)\b)", re.I
)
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
    r"(?:(?:,\s*)?(?i:(?:na |de |da )?(?:categorias?|cat\.?|tipo))[\s:]*[\"“]?(?P<named>[A-Ea-e]{1,2})\b"
    r"|(?P<bare>[B-D]|A[B-E])\b|(?P<last>[AE])(?=\s*(?:$|[,.;)/]|ou\b|or\b|com\b|e\s+[A-E]\b)))"
    r"(?P<more>(?:\s*(?:,|/|\bou\b|\be\b)\s*[A-E]\b)*)"
)
_DRIVES_TOO = {"c": "bc", "d": "bcd", "e": "bcde"}

_BREAK = re.compile(
    r"(?P<hard>[.;!?](?=\s|$)|\b(?:mas|porem|contudo|entretanto|but|however|although)\b)"
    r"|(?P<soft>,(?=\s)|[()|•·]|\s[–—-]\s|\s(?:e|and)\s)"
)
# Who a sentence is about is told by a closed set of words: family, and the people around a job.
_KIN = (
    r"(?:mae|pai|pais|irma|irmao|irmaos|irmas|espos[oa]|marido|mulher|filh[oa]s?|ti[oa]s?|avo|avos|"
    r"prim[oa]s?|sobrinh[oa]s?|namorad[oa]|noiv[oa]|cunhad[oa]|sogr[oa]|padrasto|madrasta|"
    r"mother|father|parents|sister|brother|wife|husband|son|daughter|uncle|aunt|cousin|"
    r"grandmother|grandfather|girlfriend|boyfriend)"
)
_KIN_SPEAKS = re.compile(
    rf"^(?:[oa]s? |que )?(?:minha|meu|minhas|meus|my) {_KIN}\b"
    rf"|^{_KIN} (?:de|of|to) (?:uma? |an? )?\w+"
)
_AROUND = (
    r"(?:equipes?|time|setor|departamento|empresa|clientes?|alun[oa]s?|colegas?|chefes?|gestor\w*|"
    r"estagiari[oa]s?|funcionari[oa]s?|colaborador\w*|pacientes?|pessoas|pessoal|profissionais|"
    r"analistas?|desenvolvedor\w*|programador\w*|professores|vendedores|operadores|tecnicos|"
    r"medicos|advogad[oa]s|engenheir[oa]s|consultor\w*|instrutor\w*|terceir[oa]s|fornecedor\w*|"
    r"teams?|company|department|clients?|customers?|students?|pupils|interns?|trainees|staff|"
    r"colleagues?|coworkers?|boss|manager|employees|people|users|patients|developers|engineers|"
    r"analysts|teachers|nurses|lawyers|contractors|vendors)"
)
_PEOPLE = re.compile(
    rf"(?!client|customer|fornecedor|vendor|user|pa[ct]ient|alun|student|pupil|empresa|company)"
    rf"{_AROUND}|\w+istas|\w+eiros|auxiliares|assistentes|mecanicos|atendentes|soldadores|"
    r"pintores|coordenadores|supervisores|instaladores|agentes|voluntari[oa]s|workers|painters|"
    r"assistants|volunteers|drivers|cooks|waiters|cleaners"
)
_DOES_VERB = (
    r"(?:us\w+|utiliz\w+|trabalh\w+|tem|tinha|tinham|faz\w*|cuida\w*|fala\w*|opera\w*|sab\w+|"
    r"conhec\w+|domina\w*|desenvolv\w+|atend\w+|possu\w+|mantinh\w+|mantem|era|eram|eh|sao|"
    r"us(?:es?|ed)|works?|worked|has|have|had|handles?d?|speaks?|spoke|knows?|knew|runs?|ran|"
    r"writes?|wrote|is|are|was|were|does|did|do|manages?d?|takes?|took)"
)
_AROUND_SPEAKS = re.compile(
    rf"^(?:experiencia|conhecimentos?|atuacao|vivencia|trabalho) (?:d[ao]s?) (?:minha |meu )?{_AROUND}\b"
    r"|^quem \w+.* eh (?!eu\b)"
    rf"|^(?:experience|knowledge|work) of (?:the |my )?{_AROUND}\b"
    rf"|^(?:the |my |our )?{_AROUND}['s]* (?:experience|knowledge)\b"
    rf"|^(?:[oa]s?|minhas?|meus?|noss[oa]s?|outr[oa]s?|the|my|our|other) (?:other |outr[oa]s? )?{_AROUND}"
    rf"(?: (?:de|do|da|of) \w+)?(?: \w+)? {_DOES_VERB}\b"
)
# "Treinei estagiários que usam Java": what follows is said of them. "A equipe que liderei" is not.
_RELATIVE = re.compile(
    rf"\b{_AROUND}(?: \w+){{0,2}}? (?P<theirs>(?:que|who|that) (?!eu\b|i\b|\w+(?:ei|i)\b)(?:nao )?\w+)"
)
# "Secretária de advogados com OAB": the licence is theirs. "Equipe com metas" is not a person.
_THEIR_LICENCE = re.compile(
    r"\b(?:d[eoa]s?|para|aos?|of|for|to) (?:medic|advogad|enfermeir|engenheir|contador|psicolog|"
    r"nutricionist|farmaceutic|dentist|corretor|tecnic|professor|lawyer|doctor|nurse|engineer|"
    r"accountant|teacher)\w* (?P<theirs>(?:com|with) .+)"
)
# "O time usava Kubernetes; eu cuidava dos relatórios": the person says what was hers instead.
_MINE_INSTEAD = re.compile(
    r"^(?:eu|ja eu|minha (?:atuacao|funcao|parte|responsabilidade)|meu (?:papel|trabalho)|"
    r"i|my (?:role|part|job|work))\b"
)
_LIMITED = re.compile(
    r"\b(?:pouc[oa]s? (?:conhecimento|experiencia|vivencia|contato|pratica|dominio|nocao)|nocoes|"
    r"(?:conhecimentos?|contato|experiencia|nivel|uso|ingles|dominio) (?:muito )?(?:basic[oa]s?|"
    r"superficia(?:l|is)|limitad[oa]s?|inicia(?:l|is)|rudimentar\w*|elementar\w*)|"
    r"(?:so|apenas|somente) (?:o )?(?:basico|nocoes)|(?:um )?pouco de|quase nada|"
    r"(?:little|limited|minimal|some|basic|superficial|elementary) (?:experience|knowledge|exposure|"
    r"familiarity|skills?|understanding|use)|beginner|rusty|only the basics|a (?:little|bit of))\b"
)
_A_COURSE = re.compile(
    r"\b(?:cursos?|treinamentos?|capacitacao|oficina|workshop|palestra|aulas?|disciplina|bootcamp|"
    r"certificad[oa] d[eo]|course|courses|training|class|classes|webinar|seminar)\b"
)
_TAUGHT = re.compile(
    r"\b(?:ministr\w+|lecion\w+|dei|ensin\w+|instrutor\w*|professor\w*|palestrante|monitor\w*|"
    r"taught|teach\w*|instructor|trainer|delivered|led)\b|"
    r"\b(?:training|treinando) (?:of )?(?:(?:os|as|the|new|novos|junior) )*(?:staff|hires|"
    r"employees|team\w*|colleagues|people|equipes?|funcionari\w+|colegas|pessoas)\b"
)
_DENIAL = re.compile(
    r"\b(?:nao (?!(?:so|apenas|somente|obstante)\b)(?!\w+(?:ado|ido|ivo|oso|ico|ario)\b)"
    r"\w+(?:o|ei|ava|ia)|nao (?:tenho|possuo|tive|trabalhei|atuei|sei|domino|conheco|uso|usei|utilizo|utilizei|"
    r"falo|operei|sou|ha|fiz|faco|cursei|farei|realizei|obtive|tirei|estudei|atendi|trabalho|atuo)|"
    r"nao$|(?<=: )no$|zero (?:experiencia|experience|conhecimento)|(?:farei|cursarei|tirarei|"
    r"iniciarei|comecarei)|sem (?:nenhuma )?(?:experiencia|vivencia|conhecimento)|nunca|ainda nao|"
    r"(?:have|has|had|am|is) (?:not|never)|never|not yet|no (?:experience|knowledge)|"
    r"no (?=[^.;]*\byet\b)|(?:(?:do|did|does|have|has|had|can|could)(?: not|nt)|cannot) (?!only\b)\w+|lack(?:s|ing)?|not familiar|"
    r"(?:quero|gostaria de|pretendo|desejo|busco|espero) (?:aprender|estudar|conhecer|fazer|obter|"
    r"trabalhar|atuar|me especializar|tirar|cursar|iniciar|comecar|conseguir|realizar|concluir|"
    r"ingressar|migrar|me formar)|"
    # What the person still has to learn is not something the person has.
    r"(?:preciso|precisaria|necessito|devo|tenho (?:que|de)|falta(?:-me)?|(?:i )?(?:need|have|needs|ought) to) "
    r"(?:aprender|estudar|conhecer|desenvolver|adquirir|dominar|tirar|obter|cursar|"
    r"learn|study|develop|acquire|get|take)|(?:penso|pensando|sonho|sonhando) em|(?:tenho )?vontade de|"
    r"planejo (?=\w+[aei]r\b)|aspirante a|aspiring|looking to|would love to|(?:going|about) to|"
    r"(?:i )?will (?:take|start|begin|be|get|learn)|vou (?:fazer|tirar|cursar|iniciar|comecar)|(?:tenho )?interesse em|"
    r"(?:want|would like|hope|plan|hoping|planning|wish|dream(?:ing)?) (?:to|of)|(?:meu|o meu) sonho e?h?\b|"
    r"my dream is|(?:dei|pedi|demos) baixa|(?:interested|interest) in|"
    r"(?:still|currently) learning|aprendendo)\b|"
    r"^learning (?!(?:and|disab\w+|develop\w+|manage\w+|support|experience|specialist|design\w*|center|"
    r"centre|platform|technolog\w+|outcomes|analytics|environment)\b)"
    r"|^(?:meus? |my )?(?:proxim[oa]s? (?:passos?|metas?|objetivos?|cursos?)|metas?|next steps?|"
    r"(?:career )?goals?)(?=\s*:)"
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
    r"a (?:fazer|concluir|realizar|obter|tirar|iniciar|cursar|emitir)$|to be (?:taken|completed|"
    r"scheduled)|incomplete|unfinished|pursuing|expected (?:in )?(?:\w+ )?\d{4}|"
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
# A date set for an exam or a course; "manutenção programada" is work already done.
_SCHEDULED = re.compile(
    r"^(?=.*\b(?:provas?|exames?|cursos?|certifica\w+|treinamento|formacao|cnh\w*|exam|test|course|"
    r"certification|training|(?:nr|iso|cpa|nbr)\d+)\b)"
    r".*\b(?:agendad|marcad|programad|planejad|previst)[oa]s?\b|"
    r"^(?=.*\b(?:exam|test|course|certification|training)\b).*\b(?:scheduled|booked|planned)\b"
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
# The patterns above say what a sentence denies, wishes or leaves for others. Nobody can list every
# way to say it, so before a line proves anything it must also be free of the small words these
# sentences are made of. One of them in the sentence does not deny it: it asks for a second look.
_A_CATCH = re.compile(
    r"\b(?:nao(?! (?:so|apenas|somente|obstante)\b)|nunca|jamais|nem|nenhuma?|ninguem|sem|exceto|menos(?! (?:de|que|do que)\b)|"
    r"falt(?:a|am|ou|ava|avam|ando)|negad[oa]|recusad[oa]|reprovad[oa]|reprovei|desisti\w*|parei|"
    r"larguei|deixei|abandon\w+|withdrew|withdrawn|not(?! only\b)|never|none|nobody|neither|nor|without|except|cannot|"
    # "no" is also Portuguese for "in the".
    r"(?:have|has|had|with|am|is|was|there is|there are|got) no|no (?:longer|one|experience|formal|prior|real)|"
    r"(?:do|does|did|is|are|was|were|has|have|had|ca|could|wo|would)nt|failed|denied|refused|"
    r"rejected|missing|dropped|quit|"
    # Done, but by somebody else: "cash handling was left to the front-end team".
    r"(?:left|handled|done|managed|run|performed|carried out) (?:\w+ )?(?:to|by)|"
    r"(?:feit|realizad|conduzid|executad)[oa]s? pel[oa]s?|fica(?:m|va|vam)? com|a cargo d[eoa]s?|"
    r"por conta d[eoa]s?|responsabilidade d[eoa]s?|"
    # What an employer asks for is not what the person has.
    r"exig(?:e|em|ia|id[oa]s?)|requerid[oa]s?|obrigatori[oa]s?|requisito|pede|pedem|pedid[oa]s? "
    r"(?:na|no|pel[oa])|required|requires?|mandatory|must have|nice to have|"
    r"alguem|quem|outr[oa]s? (?:pessoa|colega|setor|equipe|time|empresa|area|profissiona)\w*|"
    r"terceir\w+|contratad[oa]s?|familia|dele|dela|deles|delas|"
    # What one knew and let go, and care that one received.
    r"enferrujad[oa]|rusty|out of practice|perdi a pratica|ja (?:falei|soube|dominei)|"
    r"used to (?:speak|know)|(?:meu|minha|my) (?:acidente|cirurgia|lesao|accident|surgery|injury)|"
    r"(?:um acidente|uma queda) de (?:moto|carro|bicicleta|trabalho)|"
    r"(?:hoje|agora|ja|fully|now) (?:\S+ )?(?:recuperad[oa]|recovered)|"
    r"(?:como|as an?) (?:paciente|patient)|"
    r"someone|somebody|everyone|others|else|contracted|outsourced|family|his|her|their|"
    rf"(?:minhas?|meus?|noss[oa]s?|my|our) (?:\w+ )?(?:{_KIN}|{_AROUND}|soci[oa]s?|parceir[oa]s?|amig[oa]s?|"
    r"orientador\w*|supervisor\w*|professor\w*|partners?|friends?|roommates?|mentors?))\b"
)
_NOT_QUITE = re.compile(
    r"\b(?:ainda|quase|talvez|so|apenas|somente|pouc[oa]s?|raramente|as vezes|"
    r"(?:uma|duas|algumas|poucas) vez(?:es)?|quando (?:eu )?\w+(?:ar|er|ir)|se (?:eu|for|houver|precisar|tiver|der)|"
    r"(?:ano|mes|semana|semestre) que vem|proxim[oa]s?|em breve|futur\w+|um dia|vou|vai|irei|"
    r"farei|terei|serei|quero|queria|gostaria|pretend\w+|esper[oa]|planejo (?=\w+[aei]r\b)|penso|sonho|"
    r"almost|nearly|barely|hardly|rarely|occasionally|sometimes|only|just|maybe|once|twice|"
    r"(?:couple|few) (?:of )?times|yet|so far|until|if|someday|soon|next (?:year|month|term|"
    r"semester|spring|summer|fall|winter)|upcoming|will|would|want\w*|wish\w*|hop(?:e|ing)|"
    r"plan(?:s|ning)? to|intend\w*|aim(?:s|ing)? to|going to|hours? required)\b"
)
# How people praise their own work, or speak about a car and not about the licence.
_NO_CATCH = re.compile(
    r"\b(?:sem|without|zero) (?:qualquer |nenhum |any )?(?:supervis\w+|acident\w+|erros?|errors?|"
    r"atrasos?|delays?|dificuldades?|problemas?|issues?|inciden\w+|reclamac\w+|complaints?|carro|"
    r"veiculo|moto)\b(?: propri[oa])?"
    r"|\bnunca (?:atras\w+|falt\w+|tive (?:quebra|acidente|problema|reclamac)\w*(?: d[aeo] \w+)?)"
)
_SENTENCE = re.compile(
    r"[.;!?](?=\s|$)|,? \b(?:mas|porem|contudo|entretanto|but|however|although)\b"
)


def written_out(text: str) -> str:
    """Degrees and small words written short, in full: "B.Ed." is a bachelor's degree.

    "Every ward but pediatrics" leaves one out, and is not two sentences about both.
    """
    text = _TECHNOLOGIST.sub("Tecnólogo em ", text)
    text = _ALL_BUT.sub(r"\1 except", text)
    for short, long in _SHORT_WORDS:
        text = short.sub(long, text)
    return _SHORT_DEGREE.sub(
        lambda m: ("Bachelor" if m[1] == "B" else "Master") + _DEGREE_AREA.get(m[2], ""), text
    )


def denies_any(line: str, mentions: Callable[[str], bool]) -> bool:
    """Tell whether the line denies something, praise like "nunca tive quebra de caixa" aside."""
    denied = _NO_CATCH.sub(" ", read_claims(line).denied)
    return bool(denied.strip()) and mentions(denied)


def what_is_denied(denied: str) -> str:
    """What is left of a denial without its verb and the words that point back."""
    left = _DENIAL.sub(" ", _NO_CATCH.sub(" ", denied))
    return " ".join(w for w in tokenize(left) if w not in _VERB_ONLY and w not in _POINTS_BACK)


def still_under_way(line: str) -> bool:
    """Tell whether a sentence with a course in it also says that something has not ended."""
    text = plain(line)
    return bool(_NOT_FINISHED.search(text) or _ENDS_LATER.search(text) or _SCHEDULED.search(text))


def without_a_catch(line: str, *, about: str = "", a_little_is_enough: bool = False) -> str:
    """The sentences of a line that say something plainly, with nothing to look at twice.

    ``about`` is what is asked: "gestão de não conformidades" has no catch when that is the thing.
    """
    asked = plain(about)
    kept = []
    for sentence in _SENTENCE.split(_IS.sub("eh", written_out(line))):
        words = _NO_CATCH.sub(" ", plain(sentence))
        words = words.replace(asked, " ") if asked else words
        if _A_CATCH.search(words) or (not a_little_is_enough and _NOT_QUITE.search(words)):
            continue
        kept.append(sentence.strip())
    return ". ".join(piece for piece in kept if piece)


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


# "Nunca utilizei a linguagem", "I have never used the tool": the name was said before.
_POINTS_BACK = _words(
    "trabalhei mexi operei pratiquei apliquei exerci atuo utilizo faco fazer usar utilizar "
    "linguagem ferramenta sistema programa software tecnologia plataforma maquina equipamento "
    "idioma lingua assunto area atividade funcao tarefa pratica profissionalmente nela nele "
    "nisso disso essa esse esta este na no it this that language tool system program "
    "technology platform machine area task practice professionally the any use using practiced "
    "tried touched contato experiencia trabalho emprego ainda ate hoje contact experience work job"
)


@dataclass(frozen=True, slots=True)
class Segment:
    text: str
    standing: Standing = "affirmed"

    @property
    def limited(self) -> bool:
        """Little, basic or superficial: enough to be named, not to be called a skill."""
        return bool(_LIMITED.search(self.text)) or self.levels == (1,)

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


_NOT_THE_PERSON = frozenset({"denied", "other", "theirs"})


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
    def others(self) -> str:
        return " , ".join(item.text for item in self.segments if item.standing == "other")

    @property
    def theirs(self) -> str:
        return " , ".join(item.text for item in self.segments if item.standing == "theirs")

    @property
    def only_a_course(self) -> bool:
        """Learning it is not doing it, unless the person is the one who taught."""
        return names_a_course(self.line) and not _TAUGHT.search(plain(self.line))

    @property
    def stated(self) -> str:
        return " , ".join(item.text for item in self.stated_segments)

    @property
    def stated_segments(self) -> tuple[Segment, ...]:
        return tuple(item for item in self.segments if item.standing not in _NOT_THE_PERSON)

    @property
    def unfinished(self) -> bool:
        return any(item.standing in {"unfinished", "unsure"} for item in self.segments)


def plain(text: str) -> str:
    """Accent-free text where a code is one word: "NR 10 e 35" also reads "nr10 nr35"."""
    named = _IS.sub(
        "eh", written_out(text)
    )  # without its accent, "é" would read as "e", which starts a clause
    named = _LICENCE.sub("CNH", named)
    named = _CNH.sub(_spell_licence, named)
    named = _CODE.sub(_spell_code, named)
    normalized = re.sub(r"\bpos[ -]graduacao\b", "posgraduacao", normalize_text(named))
    return re.sub(r"['’](?:s\b)?", "", normalized)


def is_strict_code(word: str) -> bool:
    """A standard, an exam or a licence class: another number is another thing."""
    return bool(_STRICT.fullmatch(word))


def education_asked(statement: str) -> int:
    """The level of education a requirement asks for; technical courses are compared by name."""
    # "PHP 8 ou superior" asks for a version, not for a degree.
    level = _degree(re.sub(r"(\d) ou superior\b", r"\1", plain(statement)))
    return 0 if level in {1, 3} else level


def is_people(word: str) -> bool:
    return bool(_PEOPLE.fullmatch(word))


def names_a_course(statement: str) -> bool:
    return bool(_A_COURSE.search(plain(statement)))


def accepts_limited(statement: str) -> bool:
    """ "Noções de Excel", "Conhecimento básico de SAP": a little is what is asked."""
    text = plain(statement)
    return bool(_LIMITED.search(text)) or any(LEVELS.get(word) == 1 for word in tokenize(text))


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
                    under_way = segment.standing == "unfinished"
                    about = f"{segments[-1].text} {segment.text}" if under_way else ""
                    segments[-1] = Segment(about or segments[-1].text, segment.standing)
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
    segments = _hers_instead(_share_level(segments, joins))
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


def _hers_instead(segments: list[Segment]) -> list[Segment]:
    contrast = next((i for i, s in enumerate(segments) if _MINE_INSTEAD.search(s.text)), 0)
    return [
        Segment(item.text, "other") if item.standing == "theirs" and index < contrast else item
        for index, item in enumerate(segments)
    ]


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
    if _KIN_SPEAKS.search(piece):
        return [Segment(piece, "other")]
    if _AROUND_SPEAKS.search(piece):
        return [Segment(piece, "theirs")]
    relative = _RELATIVE.search(piece) or _THEIR_LICENCE.search(piece)
    if relative:
        cut = relative.start("theirs")
        return [*_read(piece[:cut].strip()), Segment(piece[cut:], "theirs")]
    denial = _DENIAL.search(piece)
    if denial:
        before, after = piece[: denial.start()].strip(" :"), piece[denial.end() :].strip()
        # "Payroll was the one thing I never touched": what is denied came first.
        inverted = re.search(r"\w (?:que(?: eu)?|eu|that(?: i)?|which i|i)$", before)
        if before and not inverted and _has_subject(after):
            return [*_read(before), Segment(piece[denial.start() :], "denied")]
        return [Segment(piece, "denied")]
    without = _WITHOUT.search(piece)
    if without:
        around = [piece[: without.start()].strip(), piece[without.end() :].strip()]
        kept = [segment for text in around for segment in _read(text) if _has_subject(text)]
        return [*kept[:1], Segment(without.group(0), "denied"), *kept[1:]]
    if _NOT_FINISHED.search(piece) or _ENDS_LATER.search(piece) or _SCHEDULED.search(piece):
        return [Segment(piece, "unfinished")]
    return [Segment(piece)]


def points_back(line: str) -> bool:
    """ "Nunca utilizei a linguagem" denies, but only the line before says what."""
    segments = read_claims(line).segments
    return bool(segments) and all(
        item.standing == "denied" and _says_nothing_alone(item) for item in segments
    )


def _says_nothing_alone(segment: Segment) -> bool:
    """A segment with only a level or a qualifier belongs to what was said before it."""
    text = _ENDS_LATER.sub(" ", _NOT_FINISHED.sub(" ", _DENIAL.sub(" ", segment.text)))
    words = [word for word in tokenize(text) if not word.isdigit()]
    if segment.standing in {"other", "theirs"}:
        return False
    if segment.standing == "affirmed":
        return bool(words) and all(word in LEVELS or word in {"nivel", "level"} for word in words)
    if segment.standing == "denied":
        return all(word in _VERB_ONLY or word in _POINTS_BACK for word in words)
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
    "accepts_limited",
    "accepts_unfinished",
    "denies_any",
    "education_asked",
    "is_people",
    "is_strict_code",
    "names_a_course",
    "plain",
    "points_back",
    "read_claims",
    "still_under_way",
    "what_is_denied",
    "without_a_catch",
    "written_out",
]
