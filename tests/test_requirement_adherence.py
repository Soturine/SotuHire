"""Vacancy requirements are read as written, for any profession, and compared honestly."""

from __future__ import annotations

import pytest
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.core.text_utils import normalize_text
from modules.matching.engine import analyze_match_v2
from modules.matching.models import MatchResultV2, RequirementMatch
from modules.matching.statement_evidence import assess_statement
from modules.parsers.job_description_parser import parse_job_description
from modules.parsers.job_requirements import stated_requirements
from tests.adherence_corpus import DEVELOPMENT, HELD_OUT, Case


def _match(resume: str, job: str, *, profile: list[str] | None = None) -> MatchResultV2:
    return analyze_match_v2(
        resume=extract_structured_resume_local(resume).output,
        job=extract_structured_job_local(job).output,
        resume_text=resume,
        profile_items=profile,
    )


def _requirements(job: str) -> dict[str, str]:
    output = extract_structured_job_local(job).output
    return {item.text: item.importance for item in output.requirements}


def _find(result: MatchResultV2, text: str) -> RequirementMatch:
    wanted = normalize_text(text)
    return next(
        match
        for exact in (True, False)
        for match in result.requirement_matches
        if (name := normalize_text(match.requirement.requirement_text))
        and (name == wanted if exact else wanted in name)
    )


@pytest.mark.parametrize("case", [*DEVELOPMENT, *HELD_OUT], ids=lambda case: case.name)
def test_requirements_match_what_a_careful_recruiter_would_say(case: Case) -> None:
    result = _match(case.resume, case.job)
    found = {
        text: (match.requirement.importance, match.match_status)
        for text in case.expected
        for match in [_find(result, text)]
    }
    assert found == case.expected
    assert len(result.requirement_matches) == len(case.expected), "no invented requirement"
    stated = [normalize_text(m.requirement.requirement_text) for m in result.requirement_matches]
    assert not [w for w in case.never_required if any(normalize_text(w) in s for s in stated)]


def test_evidence_quotes_the_line_that_supports_it() -> None:
    nurse = DEVELOPMENT[0]
    result = _match(nurse.resume, nurse.job)
    proven = _find(result, "Protocolos de segurança do paciente")
    assert "protocolos de segurança" in proven.candidate_evidence[0].evidence_text
    denied = _find(result, "UTI neonatal")
    assert "Não tenho experiência com UTI neonatal" in denied.note
    partial = _find(result, "Inglês avançado")
    assert partial.note == "O nível que aparece no currículo é menor que o pedido."


def test_a_known_skill_denied_by_the_person_is_not_evidence() -> None:
    result = _match("Habilidades\nSQL\nNunca trabalhei com Python", "Requisitos: Python, SQL, Git")
    assert _find(result, "Python").match_status == "missing"
    assert _find(result, "SQL").match_status == "met"


def test_confirmed_profile_facts_complete_a_thin_resume() -> None:
    result = _match(
        "Experiência\nVendedor", "Requisitos\n- Gestão de estoque", profile=["Gestão de estoque"]
    )
    match = _find(result, "Gestão de estoque")
    assert (match.match_status, match.evidence_source) == ("met", "profile")


@pytest.mark.parametrize(
    ("job", "expected"),
    [
        (
            "Requisitos: Python, PostgreSQL e inglês fluente obrigatório.\nDesejável: Docker e AWS.",
            {
                "Python": "required",
                "PostgreSQL": "required",
                "inglês fluente": "required",
                "Docker": "preferred",
                "AWS": "preferred",
            },
        ),
        (
            "Vamos criar APIs em Python. SQL será um diferencial.",
            {"Python": "required", "SQL": "preferred"},
        ),
        (
            "Requisitos\n- COREN (desejável)\n- Python ou Java",
            {"COREN": "preferred", "Python ou Java": "required"},
        ),
        (
            "Habilidades e Competências:\n• Pacote Office;\n• Organização\nLocal: Recife\nHorário: 8h às 17h",
            {"Pacote Office": "required", "Organização": "required"},
        ),
        ("Nosso diferencial é a cultura. Venha crescer com a gente.", {}),
    ],
)
def test_requirement_reading(job: str, expected: dict[str, str]) -> None:
    assert _requirements(job) == expected


def test_a_desirable_license_is_not_a_knockout() -> None:
    result = _match("Experiência\nAuxiliar", "Requisitos\n- Atendimento\n- COREN (desejável)")
    license_match = _find(result, "COREN")
    assert license_match.gap_severity != "knockout"


def test_a_long_list_of_requirements_does_not_sink_who_meets_most_of_it() -> None:
    skills = [
        "Excel",
        "Vendas",
        "Negociação",
        "Estoque",
        "Atendimento",
        "Caixa",
        "Logística",
        "Compras",
    ]
    job = "Requisitos\n" + "\n".join(f"- {skill}" for skill in [*skills, "Francês", "Alemão"])
    result = _match("Habilidades\n" + "\n".join(skills), job)
    assert result.score_breakdown.required_requirements_score == 80
    assert result.score_breakdown.risk_penalty <= 18


def test_ats_terms_come_from_the_requirements_not_from_the_company_pitch() -> None:
    assert parse_job_description(DEVELOPMENT[0].job).ats_keywords[:3] == [
        "graduacao",
        "enfermagem",
        "coren",
    ]


@pytest.mark.parametrize(
    ("statement", "line", "status"),
    [
        ("Inglês intermediário", "Inglês fluente", "met"),
        ("Inglês fluente", "Inglês básico", "partial"),
        ("Pós-graduação em Finanças", "Graduação em Finanças", "missing"),
        ("Java", "JavaScript e TypeScript", "missing"),
        ("Gestão de pessoas", "Gestão de estoque", "missing"),
        ("Graduação em Administração, Economia ou Contabilidade", "Bacharel em Economia", "met"),
    ],
)
def test_wording_and_levels(statement: str, line: str, status: str) -> None:
    assert assess_statement(statement, [line]).status == status


@pytest.mark.parametrize(
    "waived",
    [
        "Não é necessário experiência",
        "Não exigimos inglês",
        "Experiência não é obrigatória",
        "Dispensa experiência anterior",
        "Degree not required",
        "No experience required",
        "No prior sales experience is needed",
    ],
)
def test_what_the_ad_says_it_does_not_ask_is_not_a_requirement(waived: str) -> None:
    ad = f"Atendente\nRequisitos:\n- Boa digitação\n- {waived}\n- Ensino médio completo"
    assert [item.text for item in stated_requirements(ad)] == [
        "Boa digitação",
        "Ensino médio completo",
    ]


def test_not_mandatory_but_valued_is_preferred() -> None:
    ad = "Atendente\nRequisitos:\n- Boa digitação\n- Inglês não é obrigatório, mas é um diferencial"
    assert [(item.text, item.importance) for item in stated_requirements(ad)] == [
        ("Boa digitação", "required"),
        ("Inglês", "preferred"),
    ]


_AFTER_THE_LIST = [
    "Pay range\n$20 - $30 per hour",
    "Physical demands\nStanding for long periods",
    "Etapas do processo\nEntrevista com RH",
    "Vale-refeição de R$ 30",
    "Venha fazer parte!",
]


@pytest.mark.parametrize(
    ("bullet", "after"),
    [
        *[(bullet, after) for bullet in ("- ", "") for after in _AFTER_THE_LIST],
        # Without bullets nothing marks a plain sentence as outside the list.
        ("- ", "A empresa oferece um ambiente acolhedor para crescer."),
    ],
)
def test_the_requirements_end_where_the_list_ends(bullet: str, after: str) -> None:
    ad = f"Vendas\nRequisitos\n{bullet}Boa digitação\n{bullet}Ensino médio completo\n{after}"
    assert [item.text for item in stated_requirements(ad)] == [
        "Boa digitação",
        "Ensino médio completo",
    ]


def test_a_wrapped_bullet_is_still_the_same_list() -> None:
    ad = "Dados\nRequisitos:\n- Python e SQL para análise\nde dados em produção\n- Power BI"
    assert "Power BI" in [item.text for item in stated_requirements(ad)]


@pytest.mark.parametrize(
    ("job", "expected"),
    [
        (
            "Requisitos\n- Ensino médio completo\nDocumentos\n- CNH D\n- Curso MOPP\n- NR-35",
            ["Ensino médio completo", "CNH D", "Curso MOPP", "NR-35"],
        ),
        (
            "Requisitos\n- Graduação em Enfermagem\nCertificações\n- ACLS\n- BLS\nIdiomas\n- Inglês",
            ["Graduação em Enfermagem", "ACLS", "BLS", "Inglês"],
        ),
        (
            "Requirements\n- RN license\nEducation\n- Bachelor of Nursing\nCertifications\n- BLS",
            ["RN license", "Bachelor of Nursing", "BLS"],
        ),
        (
            "Requisitos\nTécnicos:\n- Python\n- SQL\nIdiomas: inglês avançado",
            ["Python", "SQL", "inglês avançado"],
        ),
        (
            "Requisitos:\n- Atendimento ao público em lojas de\nShopping Center e varejo\n- CNH B",
            ["Atendimento ao público em lojas de Shopping Center e varejo", "CNH B"],
        ),
        (
            "Requisitos\n- NR-10\nTreinamentos e certificados:\n- Solda MIG\nPerfil comportamental\n"
            "- Organização\nOutros\n- Morar na zona leste\nBenefícios\n- Refeição",
            ["NR-10", "Solda MIG", "Organização", "Morar na zona leste"],
        ),
        (
            "Requisitos:\n- CNH B\nExperiência com vendas\nBenefícios\n- Plano de saúde",
            ["CNH B", "Experiência com vendas"],
        ),
        (
            "Requisitos\n- Excel\nO que você vai fazer\n- Emitir notas\nNossa cultura\n- Respeito",
            ["Excel"],
        ),
    ],
)
def test_a_title_inside_the_requirements_does_not_end_them(job: str, expected: list[str]) -> None:
    assert [item.text for item in stated_requirements(job)] == expected


@pytest.mark.parametrize(
    "title",
    [
        "Pacote de benefícios", "Você será responsável por:", "Nós oferecemos:", "Incentivos",
        "Regime de contratação", "Rotina do cargo", "Funções", "Valores da empresa",
        "Documentos para admissão", "The role", "Key responsibilities", "Duties",
    ],
)  # fmt: skip
def test_only_a_title_about_requirements_goes_on_with_them(title: str) -> None:
    ad = f"Requisitos\n- Ensino médio completo\n- CNH B\n{title}\n- Seguro de vida\n- Gympass"
    assert [item.text for item in stated_requirements(ad)] == ["Ensino médio completo", "CNH B"]


def test_lines_without_bullets_stay_separate() -> None:
    ad = "Requisitos\n- CNH B\nexcel avançado\nword\nIdiomas\nInglês avançado"
    assert [item.text for item in stated_requirements(ad)] == [
        "CNH B",
        "excel avançado",
        "word",
        "Inglês avançado",
    ]


@pytest.mark.parametrize(
    ("bullet", "expected"),
    [
        ("Ensino médio completo, não é necessário experiência", ["Ensino médio completo"]),
        ("Ensino médio completo (sem necessidade de experiência)", ["Ensino médio completo"]),
        ("Não é necessário experiência, mas CNH B é obrigatória", ["CNH B"]),
        ("Inglês (não obrigatório)", []),
        ("Não é necessário experiência, ensino médio completo", ["ensino médio completo"]),
        ("Não é necessário experiência em vendas, marketing ou SAP", []),
    ],
)
def test_a_waiver_takes_only_what_it_waives(bullet: str, expected: list[str]) -> None:
    assert [item.text for item in stated_requirements(f"Requisitos:\n- {bullet}")] == expected
