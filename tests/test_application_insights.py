"""What the Insights page says about saved vacancies must come from what is known about them."""

from __future__ import annotations

import pytest
from apps.api.services.tracker import get_tracker_service
from tests.api_test_helpers import api_client


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    assert get_tracker_service().list_jobs().jobs == []
    return api_client()


def save(client, title, **fields):
    response = client.post("/api/v1/tracker/jobs", json={"title": title, **fields})
    assert response.status_code == 200, response.text
    return response.json()["data"]["job"]


def fact(client, title, type="skill", **fields):
    payload = {"source": "manual", "type": type, "title": title, **fields}
    assert client.post("/api/v1/profile/items", json=payload).status_code == 200


def data(client, name):
    return client.get(f"/api/v1/tracker/{name}").json()["data"]


def test_a_vacancy_that_was_never_compared_is_not_a_zero(client) -> None:
    save(client, "Analista", status="applied", match_score=80, ats_score=70)
    save(client, "Coordenadora", status="applied")
    save(client, "Auxiliar", status="found")

    metrics = data(client, "metrics")
    assert metrics["average_match_by_status"] == {"applied": 80.0}
    assert metrics["average_ats"] == 70.0
    assert metrics["metrics"]["average_match_score"] == 80.0


def test_no_average_when_nothing_was_compared(client) -> None:
    save(client, "Coordenadora", status="applied", source_url="https://vagas.example/1")
    assert data(client, "metrics")["average_ats"] is None
    assert data(client, "sources")["sources"][0]["average_match"] is None


def test_requirements_of_a_saved_vacancy_are_not_gaps_by_themselves(client) -> None:
    job = save(client, "Analista", requirements=["Excel avançado", "CNH B"])
    assert job["requirements"] == ["Excel avançado", "CNH B"]
    assert job["analysis"]["missing_keywords"] == []


def test_the_profile_decides_which_requirements_have_evidence(client) -> None:
    for title in ("Analista", "Assistente"):
        save(client, title, company=title, requirements=["Excel avançado", "CNH B"])
    before = {item["name"]: item for item in data(client, "requirements")["top_requirements"]}
    assert not before["Excel avançado"]["candidate_has_evidence"]

    fact(client, "Excel avançado", description="Relatórios mensais de estoque (exemplo).")
    answer = data(client, "requirements")
    after = {item["name"]: item["candidate_has_evidence"] for item in answer["top_requirements"]}
    assert after == {"Excel avançado": True, "CNH B": False}
    assert [item["name"] for item in answer["critical_gaps"]] == ["CNH B"]


def test_a_requirement_asked_once_is_not_a_repeated_gap(client) -> None:
    save(client, "Analista", requirements=["CNH B"])
    assert data(client, "requirements")["critical_gaps"] == []


def test_a_sensitive_fact_is_not_used_as_public_evidence(client) -> None:
    save(client, "Analista", requirements=["Vaga afirmativa para pessoa com deficiência"])
    fact(client, "Pessoa com deficiência", type="custom", sensitive=True)
    (item,) = data(client, "requirements")["top_requirements"]
    assert item["candidate_has_evidence"] is False


def test_applications_are_counted_in_the_week_they_were_sent(client) -> None:
    save(client, "Analista", status="found")
    job = save(client, "Coordenadora", status="found")
    client.patch(f"/api/v1/tracker/jobs/{job['id']}", json={"status": "applied"})
    client.patch(f"/api/v1/tracker/jobs/{job['id']}", json={"status": "interview"})
    (week,) = data(client, "metrics")["weekly_applications"]
    assert week["count"] == 1
    assert len(week["week"]) == len("2026-W01") and "-W" in week["week"]


def test_saving_a_known_vacancy_again_keeps_its_analysis_and_its_stage(client) -> None:
    same = {"company": "Cooperativa Fictícia", "source_url": "https://vagas.example/7"}
    first = save(client, "Analista", status="applied", match_score=80, ats_score=70, **same)
    again = save(client, "Analista", status="found", requirements=["Excel"], **same)
    assert again["id"] == first["id"]
    assert (again["status"], again["analysis"]["match_score"]) == ("applied", 80)
    assert again["requirements"] == ["Excel"]


def test_a_stage_the_person_reports_again_moves_forward(client) -> None:
    save(client, "Analista", company="Cooperativa Fictícia", status="found")
    moved = save(client, "Analista", company="Cooperativa Fictícia", status="interview")
    assert moved["status"] == "interview"


def test_requirements_outside_technology_are_read_from_the_ad() -> None:
    from modules.parsers.job_description_parser import parse_job_description

    job = parse_job_description(
        "Cargo: Técnica Agrícola\nRequisitos obrigatórios:\n- CNH B\n- Excel avançado\n"
        "Diferenciais:\n- Curso de poda\n"
    )
    assert job.required_skills == [
        "CNH B",
        "Excel avançado",
    ]  # in the order of the ad, with the level
    assert job.desired_skills == ["Curso de poda"]
