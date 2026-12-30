"""First drafts of the application texts, assembled only from confirmed facts of the resume.

No model writes here: a draft joins sentences the person already confirmed with what the ad asks for
and the resume shows. It answers in the language of the ad, leaves out what the resume does not show
and says so in a warning, and stays empty when there is no fact to stand on.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from modules.application_lab.models import ResumeEntry, ResumeSection
from modules.ats.report import AdherenceItem, AdherenceReport
from modules.core.terms import contains_term
from modules.matching.statement_evidence import assess_statement

_ENGLISH = frozenset(
    [
        "the",
        "and",
        "with",
        "for",
        "you",
        "your",
        "our",
        "we",
        "are",
        "will",
        "of",
        "to",
        "in",
        "at",
        "from",
        "by",
        "on",
        "requirements",
        "experience",
        "skills",
    ]
)
_PORTUGUESE = frozenset(
    [
        "de",
        "e",
        "com",
        "para",
        "você",
        "sua",
        "nossa",
        "que",
        "uma",
        "um",
        "em",
        "requisitos",
        "experiência",
        "não",
        "os",
        "as",
    ]
)
_WORDS = {
    "pt": {
        "shows": "Para esta vaga: {met}.",
        "greeting": "Olá! Vi a vaga{role}{at} e tenho interesse.",
        "shown": "Do que o anúncio pede, meu currículo mostra: {met}.",
        "send": "Posso enviar o currículo completo?",
        "team": "Olá, equipe de seleção ({org}),",
        "nobody": "Olá,",
        "apply": "Quero me candidatar à vaga{role}.",
        "answers": "O anúncio pede pontos que fazem parte da minha trajetória:",
        "close": "Fico à disposição para conversar.",
        "why": "A vaga pede {met}, e isso já faz parte da minha trajetória.",
        "role": " de {title}",
        "at": " ({org})",
        "and": " e ",
        "checklist": (
            "Revisar cada fato. Conferir o nome da empresa e da vaga. Anexar o currículo "
            "certo. Registrar o envio no Tracker."
        ),
    },
    "en": {
        "shows": "For this role: {met}.",
        "greeting": "Hello! I saw the{role} role{at} and I am interested.",
        "shown": "From what the ad asks for, my resume shows: {met}.",
        "send": "May I send you my full resume?",
        "team": "Hello {org} team,",
        "nobody": "Hello,",
        "apply": "I would like to apply for the{role} role.",
        "answers": "The ad asks for points that are part of my background:",
        "close": "I would be glad to talk.",
        "why": "The role asks for {met}, and that is already part of my background.",
        "role": " {title}",
        "at": " at {org}",
        "and": " and ",
        "checklist": (
            "Review every fact. Check the company and role names. Attach the right resume. "
            "Record the submission in the Tracker."
        ),
    },
}


@dataclass(frozen=True, slots=True)
class KitDraft:
    type: str
    content: str
    warnings: list[str] = field(default_factory=list)


def text_language(text: str) -> str:
    """``en`` when the text reads as English; Portuguese otherwise."""
    words = re.findall(r"[a-zà-ú]+", text.casefold())
    english = sum(word in _ENGLISH for word in words)
    return "en" if english > sum(word in _PORTUGUESE for word in words) else "pt"


def fact_line(entry: ResumeEntry) -> str:
    """One confirmed fact as a sentence, in the person's own words."""
    head = ", ".join(value.strip() for value in (entry.title, entry.subtitle) if value.strip())
    body = entry.content.strip()
    line = f"{head}: {body}" if head and body else head or body
    return line if not line or line.endswith((".", "!", "?")) else f"{line}."


def write_kit(
    sections: list[ResumeSection],
    adherence: AdherenceReport | None,
    *,
    title: str,
    organization: str,
    job_text: str,
) -> list[KitDraft]:
    """Return the drafts, in the order the screen shows them."""
    words = _WORDS[text_language(job_text)]
    entries = {
        kind: [
            entry
            for section in sections
            if section.section_type == kind and section.enabled
            for entry in section.entries
            if entry.enabled and fact_line(entry)
        ]
        for kind in dict.fromkeys(section.section_type for section in sections)
    }
    practice = [*entries.get("experience", []), *entries.get("volunteer", [])]
    projects = entries.get("projects", [])
    items = adherence.items if adherence else []
    met = [item for item in items if item.status == "met"]
    missing = [
        item.requirement
        for item in items
        if item.importance == "required" and item.status in {"missing", "in_profile"}
    ]
    names = [item.requirement for item in met][:4]
    listed = _joined(names, words["and"])

    def besides(text: str, sentence: str) -> str:
        """What the ad asks for and ``text`` does not already say."""
        rest = _joined([name for name in names if not contains_term(text, name)], words["and"])
        return words[sentence].format(met=rest) if rest else ""

    lead = [fact_line(entry) for entry in [*practice[:1], *projects[:1]]]
    facts = [entry for kind, group in entries.items() if kind != "contact" for entry in group]
    lead = lead or [fact_line(entry) for entry in facts[:2]]

    def draft(kind: str, *parts: str, warnings: list[str] | None = None) -> KitDraft:
        if not lead:
            return KitDraft(
                kind, "", ["Sem fato confirmado no currículo para escrever este texto."]
            )
        return KitDraft(kind, "\n\n".join(part for part in parts if part), warnings or [])

    named = words["role"].format(title=title.strip()) if title.strip() else ""
    at = words["at"].format(org=organization) if organization else ""
    absent = (
        [f"O anúncio também pede {', '.join(missing[:4])}, que o seu currículo não mostra."]
        if missing
        else []
    )
    role = next(iter([*practice, *projects]), None)
    about = "\n\n".join(
        fact_line(entry) for entry in [*practice[:3], *projects[:2]]
    ) or "\n\n".join(lead)
    quoted = [_quoted(item.requirement, facts) for item in met]
    answers = [_answer(item, said) for item, said in zip(met, quoted, strict=True)]
    opening = next(iter([*practice, *projects, *facts]), None)  # the fact lead[0] tells
    headline = " | ".join(value for value in (role.title if role else "", *names[:3]) if value)
    return [
        draft("headline", headline),
        draft("professional_summary", " ".join([*lead, besides(" ".join(lead), "shows")]).strip()),
        draft("about_section", about, besides(about, "shows")),
        draft(
            "recruiter_message",
            words["greeting"].format(role=named, at=at),
            " ".join([*lead[:1], besides("".join(lead[:1]), "shown")]).strip(),
            words["send"],
        ),
        draft(
            "cover_letter",
            words["team"].format(org=organization) if organization else words["nobody"],
            words["apply"].format(role=named),
            "\n".join([words["answers"], *answers]) if answers else "",
            "" if opening is not None and opening in quoted else "".join(lead[:1]),
            words["close"],
            warnings=absent,
        ),
        draft(
            "why_this_role",
            words["why"].format(met=listed) if listed else "",
            "".join(lead[:1]),
            warnings=["Escreva o que atrai você nesta vaga: o SotuHire não inventa motivação."],
        ),
        KitDraft(
            "project_highlight",
            fact_line(projects[0]) if projects else "",
            [] if projects else ["Nenhum projeto confirmado neste currículo."],
        ),
        KitDraft(
            "manual_checklist",
            words["checklist"],
            ["Esta lista é um lembrete: nada é enviado por você."],
        ),
    ]


def _quoted(requirement: str, entries: list[ResumeEntry]) -> ResumeEntry | None:
    """The fact that meets the requirement, read with the same rule as the analysis."""
    return next(
        (
            entry
            for entry in entries
            if assess_statement(requirement, [fact_line(entry)]).status == "met"
        ),
        None,
    )


def _answer(item: AdherenceItem, said: ResumeEntry | None) -> str:
    """The requirement and the fact that answers it, in the person's words."""
    requirement = item.requirement
    if said is None:
        proof = item.evidence.strip()
        repeats = not proof or proof.casefold() == requirement.casefold()
        return f"- {requirement}" if repeats else f"- {requirement}: {proof}"
    if said.title.casefold() == requirement.casefold():
        return f"- {fact_line(said)}"
    return f"- {requirement}: {', '.join(value for value in (said.title, said.content) if value)}"


def _joined(names: list[str], last: str) -> str:
    return last.join([", ".join(names[:-1]), names[-1]]) if len(names) > 1 else "".join(names)


__all__ = ["KitDraft", "fact_line", "text_language", "write_kit"]
