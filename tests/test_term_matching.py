"""Whole-term matching across ATS, Match, Radar and Tracker (SH-DEC-02/03/04)."""

from __future__ import annotations

import pytest
from apps.api.services.tracker import _has_candidate_evidence
from modules.ats.ats_score import (
    analyze_ats_issues,
    calculate_simple_ats_score,
    job_terms,
    keyword_coverage_ratio,
)
from modules.ats.match_keywords import review_keywords_with_match
from modules.core.terms import contains_term, terms_overlap
from modules.core.text_utils import extract_keywords
from modules.matching.models import CandidateEvidence, MatchRequirement
from modules.matching.requirement_matcher import match_requirement
from modules.radar.models import JobWishlist
from modules.radar.service import _score_opportunity
from modules.schemas.job_analysis import JobAnalysisSchema
from modules.storage.models import StoredAnalysis


@pytest.mark.parametrize(
    ("text", "term", "expected"),
    [
        ("JavaScript e TypeScript", "Java", False),
        ("Java e JavaScript", "Java", True),
        ("Bancos NoSQL", "SQL", False),
        ("Bancos SQL e NoSQL", "SQL", True),
        ("PostgreSQL avançado", "SQL", True),
        ("SQL", "PostgreSQL", False),
        ("C# e .NET", "C", False),
        ("C++ embarcado", "C", False),
        ("C, C++ e Python", "C", True),
        ("Linguagem C#.", "C#", True),
        ("Atividades administrativas", "TI", False),
        ("Suporte de TI", "TI", True),
        ("Participar do go-live", "Go", False),
        ("Salário de R$ 5.000", "R", False),
        ("Área de P&D", "D", False),
        ("Doctor in charge", "CTO", False),
        ("machine-learning aplicado", "Machine Learning", True),
        ("Enfermagem em UTI neonatal", "UTI", True),
        ("Utilização de planilhas", "UTI", False),
        ("Atendimento ao cliente", "", False),
    ],
)
def test_contains_term_uses_whole_terms(text: str, term: str, expected: bool) -> None:
    assert contains_term(text, term) is expected


def test_overlap_works_in_both_directions_without_substrings() -> None:
    assert terms_overlap("API REST", "REST")
    assert terms_overlap("REST", "API REST")
    assert not terms_overlap("Java", "JavaScript")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Go R C C++ C# QA SQL Python", {"go", "r", "c", "c++", "c#", "qa", "sql", "python"}),
        ("Experiência em Go e C/C++", {"go", "c", "c++"}),
        ("Analista de RH com foco em BI", {"rh", "bi", "analista", "foco"}),
        ("Análise estatística em R, com UX", {"r", "ux", "analise", "estatistica"}),
    ],
)
def test_short_professional_terms_are_keywords(text: str, expected: set[str]) -> None:
    assert set(extract_keywords(text)) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Motorista com CNH categoria C, D ou E",
        "CNH C ou D para transporte",
        "Orientação sobre vitamina C e hepatite C",
        "Ana C. Souza, coordenadora",
        "Go above and beyond for customers",
        "Apoiar a estratégia Go to market",
        "O salário vai a R$ 4.500 e o bônus a R$ 500",
        "vamos go c r ia",
    ],
)
def test_ordinary_letters_are_not_languages(text: str) -> None:
    assert not {"go", "r", "c", "ia"} & set(extract_keywords(text))


def test_english_function_words_do_not_count_as_keywords() -> None:
    keywords = extract_keywords("You will work with our team and have experience with Python")
    assert "python" in keywords
    assert not {"you", "will", "with", "our", "and", "have"} & set(keywords)


def _analysis(**updates: object) -> JobAnalysisSchema:
    values: dict[str, object] = {
        "match_score": 50,
        "ats_score": 50,
        "opportunity_fit_score": 50,
        "risk_score": 10,
        "recommendation": "save_for_later",
        "analysis_version": "match_engine_v2",
        **updates,
    }
    return JobAnalysisSchema.model_validate(values)


def test_ats_review_does_not_credit_java_from_javascript() -> None:
    analysis = _analysis(
        matched_requirements=["JavaScript", "NoSQL"], evidence_used=["resume: JavaScript"]
    )
    review = review_keywords_with_match(analysis, ["Java", "SQL", "JavaScript"])
    assert review.present == ["JavaScript"]
    assert review.missing_without_evidence == ["Java", "SQL"]


def test_match_engine_does_not_call_javascript_partial_java() -> None:
    def status(required: str, shown: str) -> str:
        return match_requirement(
            MatchRequirement(
                requirement_text=required,
                normalized_name=required,
                category="hard_skill",
                importance="required",
                confidence=0.9,
            ),
            [
                CandidateEvidence(
                    skill=shown,
                    normalized_name=shown,
                    category="hard_skill",
                    evidence_source="resume",
                    evidence_text=shown,
                )
            ],
        ).match_status

    assert status("Java", "JavaScript") == "missing"
    assert status("SQL", "NoSQL") == "missing"
    assert status("SQL", "PostgreSQL") == "partial"
    assert status("REST", "API REST") == "partial"


def test_radar_exclusion_and_skills_use_whole_terms() -> None:
    def score(description: str, **wishlist: object):
        return _score_opportunity(
            title="Pessoa desenvolvedora",
            company="Empresa",
            description=description,
            location="",
            modality="",
            seniority="",
            wishlist=JobWishlist.model_validate({"name": "Teste", **wishlist}),
            resume_text="",
        )

    assert not score("Trabalho com JavaScript", excluded_terms=["Java"]).warnings
    assert score("Trabalho com Java", excluded_terms=["Java"]).warnings
    assert any("Java" in gap for gap in score("JavaScript", required_skills=["Java"]).gaps)


def test_tracker_gap_is_not_marked_as_proven_by_a_similar_word() -> None:
    record = StoredAnalysis(
        analysis=_analysis(matched_requirements=["JavaScript"]), privacy_acknowledged=True
    )
    assert not _has_candidate_evidence([record], "Java")
    assert _has_candidate_evidence([record], "JavaScript")


RESUME = """Pessoa Fictícia
Resumo profissional
Atuação em análise de dados com relatórios, indicadores e apresentação para áreas de negócio.
Experiência
Analista na Empresa Exemplo, com consultas SQL, automação em Python e painéis de acompanhamento.
Formação
Graduação em Estatística, com projeto de conclusão sobre séries temporais.
"""


def test_job_without_identifiable_terms_is_not_scored_as_low_coverage() -> None:
    assert keyword_coverage_ratio(RESUME, "para com de") is None
    assert analyze_ats_issues(RESUME, "para com de") == []
    assert calculate_simple_ats_score(RESUME, "para com de") == 100
    assert keyword_coverage_ratio(RESUME, "Go, R, C e QA") == 0
    assert "Baixa cobertura das palavras-chave da vaga." in analyze_ats_issues(
        RESUME, "Go, R, C e QA"
    )


def test_words_in_a_paragraph_are_not_sections() -> None:
    prose = (
        "Tenho experiência em educação e resumo de projetos, com habilidades de comunicação. " * 5
    )
    assert "Poucas secoes reconheciveis por ATS." in analyze_ats_issues(prose)
    assert "Poucas secoes reconheciveis por ATS." not in analyze_ats_issues(RESUME)


LONG_AD = (
    "Sobre a empresa\n"
    + "Somos referência em inovação, cultura colaborativa, crescimento acelerado, impacto social, "
    "clientes globais, propósito, diversidade, reconhecimento, liderança, transformação digital, "
    "sustentabilidade, governança, excelência, parceria, agilidade, transparência, confiança, "
    "investimento, expansão, presença internacional, escritórios modernos e valores fortes que "
    "inspiram pessoas talentosas todos os dias em nossa jornada incrível pelo mundo inteiro.\n"
    "{heading}\n- PostgreSQL\n- Terraform\n- Go\n- Kafka\n"
    "Benefícios\n- Gympass\n- Creche\n"
)


@pytest.mark.parametrize("heading", ["Requisitos", "**O que buscamos:**", "What you will need"])
def test_job_terms_come_from_the_requirements_section(heading: str) -> None:
    assert job_terms(LONG_AD.format(heading=heading)) == ["postgresql", "terraform", "go", "kafka"]


def test_job_terms_accept_inline_requirements_and_ads_without_sections() -> None:
    assert job_terms("Vaga\nRequisitos: Python, API e SQL")[:3] == ["python", "api", "sql"]
    assert "enfermagem" in job_terms("Profissional de enfermagem para UTI com COREN ativo")
