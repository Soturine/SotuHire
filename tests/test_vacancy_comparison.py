"""Saved vacancies side by side, by the same requirement reader as the ATS review (UX-07)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from modules.storage.snapshots import JobSnapshot, SnapshotStore
from tests.api_test_helpers import authenticated_test_client

LOGISTICS = """Analista de Logística
Modalidade: híbrido
Contrato: CLT
Salário: R$ 4.500 a R$ 5.200
Requisitos:
- Excel avançado
- Experiência com controle de estoque
Diferenciais:
- Inglês
"""
KITCHEN = """Chef de cozinha
Requisitos:
- Experiência em cozinha profissional
- Curso de manipulação de alimentos
"""


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return authenticated_test_client()


def _save(tmp_path: Path, title: str, text: str) -> str:
    job = JobSnapshot(opportunity_id=title, title=title, description=text, raw_text=text)
    return SnapshotStore(tmp_path / "sotuhire.db").create_job(job).snapshot_id


def _confirm(client: TestClient, title: str, content: str) -> None:
    response = client.post(
        "/api/v1/profile/items",
        json={"type": "professional_experience", "title": title, "evidence": content},
    )
    assert response.status_code == 200, response.text


def _compare(client: TestClient, *ids: str):
    return client.post("/api/v1/application-lab/jobs/compare", json={"job_snapshot_ids": list(ids)})


def test_vacancies_are_compared_by_what_the_person_confirmed(
    client: TestClient, tmp_path: Path
) -> None:
    logistics = _save(tmp_path, "Analista de Logística", LOGISTICS)
    kitchen = _save(tmp_path, "Chef de cozinha", KITCHEN)
    _confirm(
        client, "Auxiliar de estoque", "Fiz controle de estoque e planilhas em Excel avançado."
    )

    data = _compare(client, logistics, kitchen).json()["data"]

    assert [job["job_snapshot_id"] for job in data["jobs"]] == [logistics, kitchen]
    first, second = data["jobs"]
    assert first["modality"] == "hybrid"
    assert first["contract"] == "CLT"
    assert (first["salary_min"], first["salary_max"]) == (4500, 5200)
    known = {
        item["requirement"]: item["status"]
        for item in first["adherence"]["items"]
        if item["importance"] == "required"
    }
    assert set(known.values()) <= {"in_profile", "met"}, known
    assert second["adherence"]["required"]["met"] == 0
    # what the posting does not say stays unknown instead of being guessed
    assert (second["modality"], second["contract"], second["salary_min"]) == ("unknown", "", None)


def test_a_card_saved_by_2_3_0_does_not_show_the_work_model_as_the_city(
    client: TestClient, tmp_path: Path
) -> None:
    text = "Analista\nEmpresa Exemplo\nCampinas, SP - Híbrido\nRequisitos\n- Excel"
    old = JobSnapshot(title="Analista", location="hybrid", description=text, raw_text=text)
    saved = SnapshotStore(tmp_path / "sotuhire.db").create_job(old).snapshot_id
    other = _save(tmp_path, "Chef de cozinha", KITCHEN)
    first, second = _compare(client, saved, other).json()["data"]["jobs"]
    assert (first["location"], first["modality"]) == ("Campinas, SP", "hybrid")
    assert second["location"] == ""


def test_the_comparison_has_no_ranking_score(client: TestClient, tmp_path: Path) -> None:
    ids = [_save(tmp_path, "A", LOGISTICS), _save(tmp_path, "B", KITCHEN)]
    body = _compare(client, *ids).text
    assert "score" not in body


@pytest.mark.parametrize("count", [1, 5])
def test_two_to_four_vacancies_are_compared(client: TestClient, tmp_path: Path, count: int) -> None:
    ids = [_save(tmp_path, f"Vaga {n}", f"{KITCHEN}{n}") for n in range(count)]
    response = _compare(client, *ids)
    assert response.status_code == 422
    assert "job_snapshot_ids" in response.text
    assert "adherence" not in response.text


def test_a_vacancy_that_no_longer_exists_is_reported(client: TestClient, tmp_path: Path) -> None:
    saved = _save(tmp_path, "A", LOGISTICS)
    response = _compare(client, saved, "nao-existe")
    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Uma das vagas escolhidas não está mais salva."
