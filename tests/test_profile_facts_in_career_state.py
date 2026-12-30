"""The Profile is where facts live: the Cockpit and the evidence page must read it."""

from __future__ import annotations

import pytest
from modules.copilot_v2.profile_facts import node_type_for
from tests.api_test_helpers import api_client


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return api_client()


def add(client, **item):
    response = client.post("/api/v1/profile/items", json={"source": "manual", **item})
    assert response.status_code == 200, response.text
    return response.json()["data"]["item"]


def state(client):
    return client.get("/api/v2/career-state").json()["data"]


def evidence(client, **params):
    return client.get("/api/v2/evidence", params=params).json()["data"]


def draft(client, **item):
    """An item the way an import saves it: read from a file, not confirmed yet."""
    from modules.profile.models import ProfileItem
    from modules.profile.service import UniversalCareerProfileService

    service = UniversalCareerProfileService()
    profile = service.get_profile()
    created = ProfileItem(source="resume", source_ref="resume:cv.pdf", **item)
    profile.items.append(created)
    service.store.save_active(profile)
    return created.item_id


def test_confirmed_profile_facts_are_counted_and_named(client) -> None:
    add(client, type="skill", title="Python")
    add(client, type="experience", title="Estágio em dados", skills=["python"])
    draft(client, type="certificate", title="Curso de SQL")

    result = state(client)

    assert (result["confirmed_facts"], result["facts_to_review"]) == (2, 1)
    assert result["confidence"]["data_coverage"] == pytest.approx(2 / 3)
    assert result["confirmed_strengths"] == ["Python"]
    assert result["evidence_gaps"] == ["Curso de SQL"]
    assert "PROFILE_REVIEW_REQUIRED" in {
        item["type"] for item in result["recommendation_candidates"]
    }


def test_a_skill_shown_by_an_experience_is_not_reported_as_unproven(client) -> None:
    add(client, type="skill", title="Gestão de projetos")
    kinds = {item["type"] for item in state(client)["recommendation_candidates"]}
    assert "MISSING_CRITICAL_EVIDENCE" in kinds

    add(client, type="project", title="Implantação", skills=["gestao de projetos"])
    kinds = {item["type"] for item in state(client)["recommendation_candidates"]}
    assert "MISSING_CRITICAL_EVIDENCE" not in kinds


def test_sensitive_facts_are_counted_but_never_named(client) -> None:
    add(client, type="skill", title="Dado reservado", sensitive=True)
    result = state(client)
    assert result["confirmed_facts"] == 1
    assert result["confirmed_strengths"] == []
    assert "Dado reservado" not in str(result)


def test_a_profile_change_changes_what_an_approval_was_based_on(client) -> None:
    before = state(client)["dependency_hash"]
    add(client, type="skill", title="Excel")
    assert state(client)["dependency_hash"] != before


def test_the_evidence_page_lists_and_reviews_profile_facts(client) -> None:
    item_id = draft(client, type="certificate", title="Curso de SQL", description="40 horas")

    listed = evidence(client)
    assert [(row["title"], row["review_status"], row["node_type"]) for row in listed] == [
        ("Curso de SQL", "candidate", "certification")
    ]
    assert listed[0]["source_refs"] == ["resume:cv.pdf"]

    path = f"/api/v2/evidence/profile:{item_id}/review"
    confirmed = client.patch(path, json={"review_status": "confirmed"})
    assert confirmed.json()["data"]["review_status"] == "confirmed"
    profile = client.get("/api/v1/profile").json()["data"]["profile"]
    assert profile["items"][0]["confirmed_by_user"] is True

    client.patch(path, json={"review_status": "rejected"})
    profile = client.get("/api/v1/profile").json()["data"]["profile"]
    assert profile["items"][0]["confirmed_by_user"] is False
    assert profile["items"][0]["review_status"] == "rejected"
    assert state(client)["confirmed_facts"] == 0
    assert evidence(client, review_status="rejected")[0]["title"] == "Curso de SQL"

    missing = client.patch(
        "/api/v2/evidence/profile:nao-existe/review", json={"review_status": "confirmed"}
    )
    assert missing.status_code == 404


def test_evidence_filters_reach_profile_facts(client) -> None:
    add(client, type="skill", title="Python")
    add(client, type="experience", title="Estágio em dados")
    assert [row["title"] for row in evidence(client, node_type="skill")] == ["Python"]
    assert [row["title"] for row in evidence(client, query="estagio")] == ["Estágio em dados"]
    assert len(evidence(client, limit=1)) == 1


@pytest.mark.parametrize(
    ("item_type", "expected"),
    [
        ("skill", "skill"),
        ("technical_skill", "skill"),
        ("internship", "experience"),
        ("higher_education", "education"),
        ("journal_article", "publication"),
        ("license", "professional_registration"),
        ("target_role", "career_goal"),
        ("algo_novo", "profile"),
    ],
)
def test_every_profile_type_has_an_evidence_type(item_type: str, expected: str) -> None:
    assert node_type_for(item_type) == expected
