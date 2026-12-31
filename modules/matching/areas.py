"""Which jobs, places and tasks belong to an area, for when nobody turned a model on.

A vacancy asks for "Hotelaria" and the resume says "Camareira em hotel": no word in common. This is
a small map of areas of work, not a list of sentences. It only says "this line is work of that
area"; the rules that read denials, other people, periods and courses still judge the line, and the
answer is shown to be confirmed, never as proven. It says nothing about degrees, licences or tools.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from modules.matching.claims import plain
from modules.matching.statement_evidence import meaningful_words, without_roles_of_others

# ``*`` ends a word that has other endings. ``names`` is how a vacancy calls the area; ``signs`` are
# the jobs, the places and the tasks which are, by themselves, work of that area.
_AREAS: list[tuple[str, str]] = [
    (
        "hotelaria, hotel*, hospedagem, hospitality, lodging",
        "camareir*, governanta de hotel, recepcionista de hotel, mensageiro de hotel, hotel*, "
        "pousada*, resort*, hostel*, flat hoteleiro, concierge, bellhop, bellboy, housekeep*, "
        "night auditor, front desk agent, inn, motel*, guest service*",
    ),
    (
        "contabil*, contabilidade, accounting, bookkeeping",
        "conciliacao bancaria, conciliacao contabil, conciliacoes bancarias, fechamento contabil, "
        "balancete*, balanco patrimonial, lancamento* contab*, escrituracao, apuracao de impostos, "
        "contador*, auxiliar contabil, bank reconciliation*, month end clos*, general ledger, "
        "journal entr*, trial balance*, balance sheet*, accountant*, bookkeeper*",
    ),
    (
        "financeir*, financas, finance, financial",
        "contas a pagar, contas a receber, fluxo de caixa, tesouraria, conciliacao bancaria, "
        "conciliacoes bancarias, faturamento, accounts payable, accounts receivable, cash flow, "
        "treasury, bank reconciliation*",
    ),
    (
        "recursos humanos, rh, human resources, hr",
        "folha de pagamento, recrutamento e selecao, recrutador*, admissao e demissao, "
        "departamento pessoal, triagem de curriculos, payroll, recruiter*, onboarding of new hires, "
        "benefits administration",
    ),
    (
        "logistica, logistic*, supply chain",
        "expedicao, almoxarif*, separacao de pedidos, conferente*, conferencia de carga*, "
        "roteirizacao, centro de distribuicao, empilhadeir*, estoquista*, armazem, warehouse*, "
        "order pick*, forklift*, dispatcher*, distribution center, freight, shipping clerk",
    ),
    (
        "estoque*, inventario, inventory, stock control",
        "almoxarif*, estoquista*, contagem de mercadoria*, contagem semanal das mercadorias, "
        "reposicao de mercadoria*, stock clerk*, stockroom, cycle count*, restock*",
    ),
    (
        "construcao, construcao civil, civil, obras, construction",
        "pedreiro*, servente de obra*, servente de pedreiro, mestre de obra*, canteiro de obra*, "
        "encarregado de obra*, armador de ferragem, carpinteiro de forma*, azulejista*, reboco, "
        "contrapiso, alvenaria, bricklay*, mason, masonry, construction site*, roofer*, drywall*",
    ),
    (
        "eletrica, eletricidade, electrical",
        "eletricista*, quadro* eletric*, fiacao, instalac* eletric*, electrician*, wiring, "
        "circuit breaker*",
    ),
    (
        "hidraulica, encanamento, plumbing",
        "encanador*, bombeiro hidraulico, desentup*, tubulac*, plumber*, pipefitter*",
    ),
    (
        "limpeza, higienizacao, conservacao, cleaning, janitorial",
        "faxineir*, diarista*, faxina*, auxiliar de limpeza, servicos gerais, gari, janitor*, "
        "cleaner*, housekeep*, custodian*",
    ),
    (
        "gastronomia, cozinha, culinaria, food service, culinary, kitchen",
        "cozinheir*, chef de cozinha, sous chef, confeiteir*, padeir*, pizzaiol*, chapeir*, "
        "auxiliar de cozinha, ajudante de cozinha, merendeir*, line cook*, head cook, prep cook*, "
        "pastry chef*, baker, cook at",
    ),
    (
        "restaurante*, bares, bar, restaurant*, bartending",
        "garcom, garconete*, garcons, bartender*, barman, cumim, maitre, cozinheir*, pizzaiol*, "
        "waiter*, waitress*, barista*, busser*, tended bar, line cook*",
    ),
    (
        "varejo, comercio, retail",
        "balconista*, vendedor* de loja, operador* de caixa, repositor*, supermercado*, "
        "vendedor* em loja, gerente de loja, loja de *, shop assistant*, sales associate*, "
        "store manager*, store clerk*, cashier*, supermarket*, shoe shop, department store",
    ),
    (
        "vendas, comercial, sales, selling",
        "vendedor*, representante comercial, prospeccao de clientes, carteira de clientes, "
        "corretor*, televendas, salesperson, sales associate*, sales rep*, account executive*, "
        "closed deals",
    ),
    (
        "atendimento, atendimento ao cliente, cliente*, publico, customer service, customer support",
        "balconista*, atendente*, recepcionista*, telemarketing, call center, sac, caixa de *, "
        "garcom, garconete*, receptionist*, help desk, support agent*, front desk",
    ),
    (
        "caixa, cash handling, cash",
        "operador* de caixa, fechamento de caixa, sangria, cashier*, ran the till, balanced the "
        "drawer, balanced the till",
    ),
    (
        "administrativ*, escritorio, secretariado, administrative, clerical, office administration",
        "secretari*, arquivamento, protocolo de documentos, auxiliar de escritorio, escriturari*, "
        "controle de documentos, office assistant*, office clerk*, secretary, data entry, filing",
    ),
    (
        "saude, area da saude, hospitalar, healthcare, health care, hospital",
        "enfermeir*, tecnic* de enfermagem, auxiliar de enfermagem, medic*, fisioterapeuta*, "
        "hospital, hospitais, uti, upa, posto de saude, ubs, clinica medica, pronto socorro, "
        "ambulatorio, nurse*, nursing home, icu, medical assistant*, paramedic*, phlebotomist*",
    ),
    (
        "enfermagem, nursing",
        "enfermeir*, tecnic* de enfermagem, auxiliar de enfermagem, registered nurse*, "
        "licensed practical nurse*, administracao de medicament*, sinais vitais",
    ),
    (
        "idosos, geriatria, elderly, elder care, senior care",
        "cuidador* de idoso*, casa de repouso, instituicao de longa permanencia, ilpi, "
        "caregiver for elderly, nursing home, assisted living",
    ),
    (
        "criancas, infantil, educacao infantil, childcare, early childhood, children",
        "baba, babas, creche*, bercario*, monitor* infantil, recreador*, nanny, nannies, "
        "babysitter*, babysat, daycare*, preschool*, kindergarten",
    ),
    (
        "educacao, ensino, docencia, sala de aula, teaching, education, classroom",
        "professor*, docente*, lecionei, ministrei aulas, tutor*, teacher*, taught, "
        "instructor*, school teacher*",
    ),
    (
        "escolar, escola*, school",
        "professor*, merendeir*, inspetor* de alunos, secretari* escolar, colegio*, escola*, "
        "teacher*, elementary school, high school teacher*, school",
    ),
    (
        "juridic*, direito, advocacia, legal, law",
        "advogad*, escritorio de advocacia, peticoes, peticao, audiencia* trabalhista*, "
        "acompanhamento processual, paralegal*, attorney*, lawyer*, litigation, law firm*",
    ),
    (
        "agronegocio, agricol*, agricultura, agropecuari*, rural, agriculture, farming, farm",
        "tratorista*, fazenda*, lavoura*, colheita*, plantio, ordenha*, pecuaria, gado, "
        "agronom*, cooperativa de graos, trabalhador rural, farmhand*, ranch*, crop*, harvest*, "
        "livestock, dairy farm*",
    ),
    (
        "pecuaria, gado, animais de fazenda, livestock, cattle",
        "vaqueir*, ordenha*, curral, bezerr*, gado, manejo de rebanho, ranch hand*, cattle, "
        "milked, herd*",
    ),
    (
        "seguranca patrimonial, vigilancia, security guard, private security",
        "vigilante*, porteiro*, vigia*, ronda*, controle de acesso, guarda patrimonial, "
        "security guard*, security officer*, night watchman, patrol*",
    ),
    (
        "transporte*, transporte de passageiros, transportation, trucking",
        "caminhoneir*, motorista*, carreteir*, motoboy*, taxista*, frete*, truck driver*, "
        "bus driver*, courier*, delivery driver*",
    ),
    (
        "conducao, conducao de veiculos, direcao, driving",
        "caminhoneir*, motorista*, carreteir*, motoboy*, taxista*, truck driver*, bus driver*, "
        "delivery driver*, taxi driver*",
    ),
    (
        "beleza, estetica, beauty",
        "cabeleireir*, manicure*, pedicure*, maquiador*, maquiagem, depilador*, esteticista*, "
        "designer de sobrancelha*, barbeiro*, salao de beleza, hairdresser*, hair stylist*, "
        "nail technician*, barber*, makeup artist*, esthetician*",
    ),
    (
        "industria, industrial, fabrica, chao de fabrica, manufacturing, factory, production line",
        "operador* de producao, linha de producao, linha de montagem, auxiliar de producao, "
        "torneiro mecanico, fabrica*, metalurgic*, assembly line, machine operator*, machinist*, "
        "factory, plant operator*",
    ),
    (
        "manutencao, maintenance",
        "mecanico de manutencao, eletricista de manutencao, manutentor*, zelador*, "
        "maintenance technician*, handyman, millwright*",
    ),
    (
        "mecanica, mecanica automotiva, automotiva, automotive, auto repair",
        "mecanic* de automove*, mecanic* de carro*, mecanico automotivo, oficina mecanica, "
        "troca de embreagem, auto mechanic*, car mechanic*, brake repair*, engine repair*",
    ),
    (
        "costura, confeccao, sewing, tailoring",
        "costureir*, alfaiate*, modelista*, facao de costura, seamstress*, tailor*, alterations",
    ),
    (
        "marcenaria, moveis, woodworking, carpentry",
        "marceneir*, marcenaria, moveis planejados, montador* de moveis, carpenter*, "
        "cabinetmaker*, joiner*",
    ),
    (
        "jardinagem, paisagismo, landscaping, gardening",
        "jardineir*, poda de *, corte de grama, gardener*, landscaper*, mowed lawns, "
        "planted hedges",
    ),
    (
        "turismo, viagens, tourism, travel industry",
        "guia de turismo, agencia de viagens, agente de viagens, comissari* de bordo, "
        "tour guide*, travel agent*, travel agency, flight attendant*",
    ),
    (
        "eventos, events, event planning",
        "cerimonialista*, buffet de festas, organizacao de casamentos, montagem de palco, "
        "wedding planner*, event coordinator*, banquet*",
    ),
    (
        "marketing, marketing digital, digital marketing, publicidade, advertising",
        "campanhas no google ads, campanhas no meta ads, trafego pago, social media, "
        "redacao publicitaria, copywriter*, seo, google ads, paid campaigns, email campaigns",
    ),
    (
        "redes sociais, midias sociais, social media",
        "social media, posts para instagram, conteudo para instagram, calendario editorial, "
        "community manager*, instagram content",
    ),
    (
        "ti, tecnologia da informacao, informatica, it, information technology",
        "suporte tecnico em informatica, tecnico em informatica, desenvolvedor*, programador*, "
        "administrador* de redes, help desk, helpdesk, software developer*, software engineer*, "
        "sysadmin*, network administrator*, it support",
    ),
    (
        "desenvolvimento de software, programacao, software development, programming, coding",
        "desenvolvedor*, programador*, engenheir* de software, software developer*, "
        "software engineer*, backend developer*, front end developer*, full stack developer*",
    ),
    (
        "analise de dados, dados, data analysis, data analytics",
        "analista de dados, cientista de dados, analista de bi, data analyst*, data scientist*, "
        "business intelligence analyst*",
    ),
    (
        "design grafico, design, graphic design",
        "designer grafic*, identidade visual, diagramacao, graphic designer*, logo design*",
    ),
    (
        "imobiliari*, mercado imobiliario, real estate",
        "corretor* de imoveis, imobiliaria*, contratos de aluguel, vistoria de imoveis, "
        "real estate agent*, realtor*, leasing agent*, property manager*",
    ),
    (
        "setor publico, publico, administracao publica, gestao publica, public sector, government",
        "prefeitura*, servidor* public*, concursad*, secretaria municipal, secretaria estadual, "
        "camara municipal, city hall, civil servant*, municipal government",
    ),
    (
        "social, assistencia social, social work",
        "assistente social, cras, creas, conselho tutelar, social worker*, case manager*, "
        "homeless shelter*",
    ),
    (
        "gestao de pessoas, gestao de equipe, lideranca, lideranca de equipe, chefia, "
        "people management, team leadership, team management, supervisory, leadership",
        "encarregad* de *, chefe de *, supervisor* de *, gerente de *, coordenador* de *, "
        "lider de equipe, shift lead, team lead*, shift supervisor*, foreman, crew chief*",
    ),
    (
        "bancari*, banco, banking",
        "gerente de contas, agencia bancaria, caixa bancario, escriturario de banco, "
        "bank teller*, loan officer*",
    ),
    (
        "veterinari*, clinica veterinaria, veterinary, animal care",
        "medic* veterinari*, auxiliar veterinari*, banho e tosa, tosador*, petshop, pet shop, "
        "veterinarian*, vet tech*, dog groomer*",
    ),
    (
        "telecomunicacoes, telecom, telecommunications",
        "instalador* de fibra, fibra optica, cabeamento estruturado, cabista*, fiber optic*, "
        "cable technician*",
    ),
]
# "Vendas para hotéis" and "hotel clients" are not working in one.
_FOR_THEM = r"(?<!para )(?<!pra )(?<!for )(?<!to )(?<!client )(?<!cliente )(?<!clientes )"


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


@dataclass(frozen=True, slots=True)
class _Area:
    names: re.Pattern[str]
    signs: re.Pattern[str]


def _any_of(listed: str, *, before: str = "") -> re.Pattern[str]:
    terms = [term.strip() for term in listed.split(",") if term.strip()]
    written = [r"\w*".join(map(re.escape, term.split("*"))) for term in terms]
    return re.compile(rf"\b{before}(?:{'|'.join(sorted(written, key=len, reverse=True))})\b")


@lru_cache(maxsize=1)
def _areas() -> list[_Area]:
    return [_Area(_any_of(names), _any_of(signs, before=_FOR_THEM)) for names, signs in _AREAS]


def names_an_area(requirement: str) -> bool:
    return bool(_asked(requirement))


def work_of_the_area(requirement: str, line: str) -> bool:
    """Tell whether ``line`` names a job, a place or a task of the area the requirement asks for."""
    said = without_roles_of_others(plain(line))
    return any(area.signs.search(said) for area in _asked(requirement))


@lru_cache(maxsize=512)
def _asked(requirement: str) -> tuple[_Area, ...]:
    """The areas named, when the area is all that is asked: "hotelaria de luxo" says more."""
    words = [word for word in meaningful_words(requirement) if word not in _ABOUT_AN_AREA]
    text = plain(requirement)
    return tuple(
        area
        for area in _areas()
        if words and all(any(word in name.split() for name in _found(area, text)) for word in words)
    )


# Words a vacancy adds to the name of an area without asking for more.
_ABOUT_AN_AREA = _words(
    "ramo mercado trabalho rotina rotinas ambiente ambientes servico servicos industry sector "
    "field work working environment roles role"
)


def _found(area: _Area, text: str) -> list[str]:
    return [found.group(0) for found in area.names.finditer(text)]


__all__ = ["names_an_area", "work_of_the_area"]
