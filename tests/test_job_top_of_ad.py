"""The usual top of an ad (title, company, place) and the list of duties, without any label."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from modules.parsers.job_description_parser import parse_job_description

PERSONA = json.loads(
    (Path(__file__).resolve().parents[1] / "tools/media/script/persona.json").read_text("utf-8")
)


@pytest.mark.parametrize(
    ("language", "company", "place", "first_duty"),
    [
        ("pt", "Rota Clara Distribuição (empresa fictícia)", "Campinas, SP",
         "Planejar rotas de entrega e acompanhar prazos"),
        ("en", "Clear Route Distribution (fictional company)", "Austin, TX",
         "Plan delivery routes and track deadlines"),
    ],
)  # fmt: skip
def test_an_ordinary_ad(language: str, company: str, place: str, first_duty: str) -> None:
    job = parse_job_description(PERSONA[language]["job"])
    assert (job.company, job.location, job.modality) == (company, place, "hybrid")
    assert job.responsibilities[0] == first_duty and len(job.responsibilities) == 2
    assert {"Excel avançado", "Advanced Excel"} & set(job.required_skills)
    assert "Excel" not in job.required_skills


@pytest.mark.parametrize(
    "top",
    [
        "Analista de Qualidade\nBuscamos alguém organizado.\nCampinas, SP",
        "Analista de Qualidade\nVaga remota\nTrabalhe de casa",
        "Analista de Qualidade\nCampinas, SP\nPresencial",
        "Analista de Qualidade\nSobre a vaga:\nCampinas, SP",
        "Analista de Qualidade\nEmpresa Exemplo\nSomos líderes de mercado",
    ],
)
def test_a_line_that_may_not_be_the_company_is_left_for_the_person(top: str) -> None:
    job = parse_job_description(f"{top}\nRequisitos\n- Excel")
    assert job.company == ""
    assert "Empresa não informada." in job.risk_flags


def test_duties_stop_at_the_next_heading() -> None:
    job = parse_job_description(
        "Cozinheira\nO que você vai fazer:\n- Preparar o almoço\n- Cuidar do estoque.\n"
        "Requisitos\n- Experiência em cozinha\nBenefícios\n- Vale-transporte"
    )
    assert job.responsibilities == ["Preparar o almoço", "Cuidar do estoque"]
    assert parse_job_description("Cozinheira\nRequisitos\n- Cozinha").responsibilities == []
