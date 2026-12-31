"""Turn what the person wants to do into review steps, with transparent rules.

The text is matched against a small list of career goals; it is never executed or given authority.
Each step says why it is there and which screen it opens. When no goal is recognized the plan says
so and falls back to the general review list, instead of pretending. A model the person chose to ask
may then name the goal, from the same list: it cannot add a step or a screen.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from modules.copilot_v2.models import CareerState, EvidenceNode
from modules.core.text_utils import counted, normalize_text
from modules.matching.statement_evidence import meaningful_words, mentions_all

MAX_STEPS = 6
MAX_GOALS = 2


@dataclass(frozen=True, slots=True)
class PlannedStep:
    code: str
    title: str
    why: str
    route: str
    evidence_refs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PlanReading:
    """What was understood, shown to the person beside the steps."""

    goals: tuple[str, ...]
    topic: str
    steps: tuple[PlannedStep, ...]

    @property
    def recognized(self) -> bool:
        return bool(self.goals)


@dataclass(frozen=True, slots=True)
class _Goal:
    code: str
    signals: re.Pattern[str]
    related_actions: tuple[str, ...]
    steps: tuple[PlannedStep, ...] = field(default=())


def _step(code: str, title: str, why: str, route: str) -> PlannedStep:
    return PlannedStep(code=code, title=title, why=why, route=route)


_GOALS = (
    _Goal(
        "interview",
        re.compile(r"\b(?:entrevist\w+|interview\w*|dinamica de grupo)\b"),
        ("INTERVIEW_PREP_DUE",),
        (
            _step(
                "interview_stories",
                "Preparar histórias reais para a entrevista",
                "Cada resposta parte de um fato que você confirmou.",
                "/interviews",
            ),
            _step(
                "interview_job",
                "Reler a vaga e as lacunas",
                "As perguntas costumam mirar no que o currículo não mostra.",
                "/match",
            ),
        ),
    ),
    _Goal(
        "public_exam",
        re.compile(r"\b(?:concurso\w*|edital|editais|prova objetiva|cargo publico)\b"),
        (),
        (
            _step(
                "exam_notice",
                "Ler o edital e conferir requisitos e prazos",
                "Requisito e data valem o que está no edital, não o resumo.",
                "/public-exams",
            ),
        ),
    ),
    _Goal(
        "academic",
        re.compile(
            r"\b(?:mestrado|doutorado|bolsa|lattes|academic\w+|pesquisador\w*|masters?|phd)\b"
        ),
        ("PROFILE_REVIEW_REQUIRED",),
        (
            _step(
                "academic_facts",
                "Conferir formação, publicações e projetos",
                "Seleções acadêmicas pedem comprovação de cada item.",
                "/profile",
            ),
        ),
    ),
    _Goal(
        "transition",
        re.compile(
            r"\b(?:migrar|transic\w+|recoloc\w+|mudar (?:de|para)|virar|trocar de (?:area|carreira)|"
            r"career change|move into|switch(?:ing)? to|become)\b"
        ),
        ("MISSING_CRITICAL_EVIDENCE", "PORTFOLIO_GAP"),
        (
            _step(
                "transition_market",
                "Comparar vagas da área com o que você já comprova",
                "Mostra as lacunas reais antes de escolher um curso.",
                "/radar",
            ),
            _step(
                "transition_resume",
                "Criar uma variante de currículo para a nova área",
                "O Currículo Mestre fica igual; só a variante muda de foco.",
                "/resume-studio",
            ),
        ),
    ),
    _Goal(
        "application",
        re.compile(
            r"\b(?:candidat\w+|aplicar|vaga (?:da|na|do|no|de)|apply\w*|application\w*|"
            r"carta de apresentacao|cover letter)\b"
        ),
        ("RESUME_STALE", "HIGH_FIT_OPPORTUNITY"),
        (
            _step(
                "application_lab",
                "Montar a candidatura no Application Lab",
                "Junta vaga, evidências, currículo e revisão em uma sequência só.",
                "/application-lab",
            ),
        ),
    ),
    _Goal(
        "resume",
        re.compile(r"\b(?:curriculo\w*|cv|resume|ats)\b"),
        ("RESUME_STALE", "PROFILE_REVIEW_REQUIRED"),
        (
            _step(
                "resume_studio",
                "Revisar o Currículo Mestre",
                "As variantes partem dele.",
                "/resume-studio",
            ),
            _step(
                "resume_read",
                "Conferir como o arquivo é lido",
                "Um PDF bonito pode sair fora de ordem em outros leitores.",
                "/ats",
            ),
        ),
    ),
    _Goal(
        "portfolio",
        re.compile(r"\b(?:portfolio\w*|github|projetos? (?:pessoa\w+|proprios?|autora\w+)|case)\b"),
        ("PORTFOLIO_GAP", "MISSING_CRITICAL_EVIDENCE"),
        (
            _step(
                "portfolio_item",
                "Escolher um projeto e descrever o seu papel nele",
                "Papel e resultado dizem mais que a lista de ferramentas.",
                "/portfolio",
            ),
        ),
    ),
    _Goal(
        "follow_up",
        re.compile(r"\b(?:retorno|follow.?up|acompanhar|cobrar|prazos?|resposta da empresa)\b"),
        ("APPLICATION_FOLLOW_UP_DUE",),
        (
            _step(
                "follow_up",
                "Rever candidaturas sem resposta",
                "Você decide se e quando escrever; nada é enviado por aqui.",
                "/tracker",
            ),
        ),
    ),
    _Goal(
        "search",
        re.compile(
            r"\b(?:(?:procur|busc|encontr|ach)\w+ (?:\w+ ){0,2}(?:vagas?|emprego|trabalho|"
            r"oportunidades?|estagio)|(?:primeiro )?emprego|estagio|job search|find (?:a )?jobs?)\b"
        ),
        ("HIGH_FIT_OPPORTUNITY",),
        (
            _step(
                "search_radar",
                "Definir o que procurar no Radar",
                "Cargo, local e requisitos deixam a busca repetível.",
                "/radar",
            ),
        ),
    ),
    _Goal(
        "learning",
        re.compile(r"\b(?:aprend\w+|estudar|capacitac\w+|certificac\w+|learn\w*|study)\b"),
        ("MISSING_CRITICAL_EVIDENCE",),
        (
            _step(
                "learning_gaps",
                "Escolher a lacuna que mais se repete nas vagas",
                "Estudar o que as vagas pedem rende mais que seguir uma lista.",
                "/career",
            ),
        ),
    ),
)
_ACTION_ROUTES = {
    "APPLICATION_FOLLOW_UP_DUE": "/tracker",
    "INTERVIEW_PREP_DUE": "/interviews",
    "PROFILE_REVIEW_REQUIRED": "/evidence",
    "PORTFOLIO_GAP": "/portfolio",
    "MISSING_CRITICAL_EVIDENCE": "/evidence",
    "RESUME_STALE": "/resume-studio",
    "HIGH_FIT_OPPORTUNITY": "/radar",
}
_NOT_A_TOPIC = frozenset(
    [
        "acho",
        "agora",
        "ajuda",
        "ajudar",
        "amanha",
        "an",
        "apply",
        "area",
        "atualizar",
        "buscar",
        "busco",
        "career",
        "carreira",
        "change",
        "com",
        "comecar",
        "como",
        "conseguir",
        "criar",
        "dentro",
        "emprego",
        "encontrar",
        "entrar",
        "escrever",
        "fazer",
        "find",
        "get",
        "gostaria",
        "help",
        "hoje",
        "how",
        "i",
        "into",
        "job",
        "jobs",
        "life",
        "melhorar",
        "mes",
        "meu",
        "meus",
        "minha",
        "minhas",
        "montar",
        "move",
        "mudar",
        "my",
        "need",
        "nova",
        "novo",
        "novos",
        "para",
        "plano",
        "preciso",
        "preparar",
        "prepare",
        "primeira",
        "primeiro",
        "procurar",
        "próxima",
        "proximo",
        "quero",
        "revisar",
        "semana",
        "sobre",
        "trabalho",
        "vaga",
        "vagas",
        "vida",
        "virar",
        "want",
    ]
)


def read_intent(
    intent: str,
    state: CareerState,
    confirmed: list[EvidenceNode],
    *,
    named: str = "",
    topic: str = "",
) -> PlanReading:
    """Choose the steps for ``intent`` from the person's current state.

    ``named`` and ``topic`` are what an optional model read; they only count when the rules
    recognized no goal, and an unknown name is ignored.
    """
    text = normalize_text(intent)
    found = sorted(
        ((match, goal) for goal in _GOALS if (match := goal.signals.search(text))),
        key=lambda item: item[0].start(),
    )
    goals: list[_Goal] = []
    end = -1
    for match, goal in found:
        if match.start() >= end and len(goals) < MAX_GOALS:  # one phrase names one goal
            goals.append(goal)
            end = match.end()
    by_rules = bool(goals)
    if not by_rules:
        goals = [goal for goal in _GOALS if goal.code == named]
    if not goals:
        return PlanReading((), "", tuple(_from_state(state, None))[:MAX_STEPS])

    topic = _topic(intent, goals) if by_rules else topic
    related = {action for goal in goals for action in goal.related_actions}
    steps = [
        *_from_state(state, related),
        *_about_topic(topic, confirmed),
        *(step for goal in goals for step in goal.steps),
    ]
    if any(step.code == "INTERVIEW_PREP_DUE" for step in steps):
        steps = [step for step in steps if step.code != "interview_stories"]
    return PlanReading(tuple(goal.code for goal in goals), topic, tuple(steps[:MAX_STEPS]))


def _from_state(state: CareerState, related: set[str] | None) -> list[PlannedStep]:
    """Current recommendations: all of them, or the related ones plus what cannot wait."""
    return [
        PlannedStep(
            code=action.type,
            title=action.reason,
            why=action.impact,
            route=_ACTION_ROUTES.get(action.type, "/dashboard"),
            evidence_refs=tuple(action.evidence_refs),
        )
        for action in state.recommendation_candidates
        if related is None or action.type in related or action.urgency == "critical"
    ]


def _about_topic(topic: str, confirmed: list[EvidenceNode]) -> list[PlannedStep]:
    if not topic:
        return []
    proof = [
        node
        for node in confirmed
        if not node.sensitive and mentions_all(f"{node.title} {node.summary}", topic)
    ]
    if proof:
        return [
            PlannedStep(
                code="topic_known",
                title=f"Partir do que você já comprova sobre {topic}",
                why=counted(f"{len(proof)} [fato confirmado|fatos confirmados]: ")
                + ", ".join(node.title for node in proof[:3])
                + ".",
                route="/evidence",
                evidence_refs=tuple(node.node_id for node in proof[:20]),
            )
        ]
    return [
        PlannedStep(
            code="topic_unknown",
            title=f"Registrar o que você já fez sobre {topic}, se houver",
            why="Nenhum fato confirmado fala disso. Curso, projeto e trabalho voluntário contam.",
            route="/profile",
        )
    ]


def _topic(intent: str, goals: list[_Goal]) -> str:
    """The subject left after the goal words, written as the person wrote it."""
    kept: list[str] = []
    for clause in re.split(r"[.!?\n;,]", intent):
        words = []
        for word in clause.split():
            plain = normalize_text(word).strip("\"'“”()")
            known = any(goal.signals.search(plain) for goal in goals)
            words.append("" if known or plain in _NOT_A_TOPIC else word.strip("\"'“”()"))
        run = _longest_run(words)
        if _weight(run) >= max(1, _weight(" ".join(kept))):
            kept = run.split()
    return " ".join(kept[:6])


def _weight(text: str) -> int:
    return len(meaningful_words(text))


def _longest_run(words: list[str]) -> str:
    best: list[str] = []
    current: list[str] = []
    for word in [*words, ""]:
        if word:
            current.append(word)
            continue
        while current and not meaningful_words(current[0]):
            current.pop(0)
        while current and not meaningful_words(current[-1]):
            current.pop()
        if _weight(" ".join(current)) >= max(1, _weight(" ".join(best))):
            best = current
        current = []
    return " ".join(best)


__all__ = ["PlanReading", "PlannedStep", "read_intent"]
