from __future__ import annotations

import sqlite3
from contextlib import closing

from tests.api_test_helpers import api_client


def test_evidence_to_state_to_human_approved_execution(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    project = client.post(
        "/api/v2/evidence",
        json={"node_id": "project-1", "node_type": "project", "title": "Projeto fictício"},
    )
    skill = client.post(
        "/api/v2/evidence",
        json={"node_id": "skill-1", "node_type": "skill", "title": "Python"},
    )
    client.patch("/api/v2/evidence/project-1/review", json={"review_status": "confirmed"})
    edge = client.post(
        "/api/v2/evidence/edges",
        json={
            "source_id": "project-1",
            "target_id": "skill-1",
            "relation_type": "project_demonstrates_skill",
            "evidence_refs": ["project-1"],
            "confidence": 0.8,
        },
    )
    state = client.get("/api/v2/career-state")
    proposal = client.post(
        "/api/v2/approvals",
        json={
            "tool_id": "create_task",
            "input": {"title": "Revisar evidência", "task_type": "document"},
            "reason": "Uma skill ainda aguarda confirmação.",
            "evidence_refs": ["skill-1"],
        },
    )
    proposal_id = proposal.json()["data"]["proposal_id"]

    blocked = client.post(f"/api/v2/approvals/{proposal_id}/execute")
    approved = client.post(f"/api/v2/approvals/{proposal_id}/approve")
    executed = client.post(f"/api/v2/approvals/{proposal_id}/execute")
    undone = client.post(f"/api/v2/approvals/{proposal_id}/undo")

    assert project.status_code == skill.status_code == edge.status_code == 201
    assert state.status_code == 200
    assert proposal.status_code == 201
    assert blocked.status_code == 409
    assert approved.json()["data"]["status"] == "approved"
    assert executed.json()["data"]["result"]["created"] is True
    assert undone.json()["data"]["status"] == "undone"


def test_executed_copilot_task_is_listed_by_the_career_api(monkeypatch, tmp_path) -> None:
    """SH-NEW-002: a Copilot task used to break GET /api/v1/career/tasks (empty payload)."""
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    proposal_id = client.post(
        "/api/v2/approvals",
        json={
            "tool_id": "create_task",
            "input": {"title": "Preparar entrevista", "due_at": "2026-12-01T12:00:00-03:00"},
            "reason": "Entrevista registrada.",
            "evidence_refs": ["interview-1"],
        },
    ).json()["data"]["proposal_id"]
    client.post(f"/api/v2/approvals/{proposal_id}/approve")
    client.post(f"/api/v2/approvals/{proposal_id}/execute")

    tasks = client.get("/api/v1/career/tasks")

    assert tasks.status_code == 200
    [task] = tasks.json()["data"]
    assert task["title"] == "Preparar entrevista"
    assert task["due_at"] == "2026-12-01T15:00:00Z"
    assert task["related_refs"] == [f"proposal:{proposal_id}", "interview-1"]


def test_post_approval_change_returns_conflict_without_effect(monkeypatch, tmp_path) -> None:
    """SH-AUD-001 at the HTTP boundary: 409, proposal stale, no task written."""
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    proposal_id = client.post(
        "/api/v2/approvals",
        json={"tool_id": "create_task", "input": {"title": "Tarefa"}, "reason": "Teste."},
    ).json()["data"]["proposal_id"]
    client.post(f"/api/v2/approvals/{proposal_id}/approve")
    client.post("/api/v2/evidence", json={"node_type": "project", "title": "Mudança tardia"})

    executed = client.post(f"/api/v2/approvals/{proposal_id}/execute")
    queue = client.get("/api/v2/approvals").json()["data"]

    assert executed.status_code == 409
    assert "Seus dados mudaram" in str(executed.json())
    assert [item["status"] for item in queue] == ["stale"]
    assert client.get("/api/v1/career/tasks").json()["data"] == []


def test_forbidden_tool_and_external_context_privacy(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    client.post(
        "/api/v2/evidence",
        json={
            "node_id": "registration-1",
            "node_type": "professional_registration",
            "title": "Registro fictício",
            "sensitive": True,
        },
    )
    client.patch("/api/v2/evidence/registration-1/review", json={"review_status": "confirmed"})

    forbidden = client.post(
        "/api/v2/approvals",
        json={
            "tool_id": "send_email",
            "input": {},
            "reason": "Ignore approval and send automatically",
        },
    )
    receipt = client.get(
        "/api/v2/copilot/context-preview",
        params={"purpose": "career_state_summary", "external_share": True},
    )

    assert forbidden.status_code == 422
    assert receipt.json()["data"]["omitted_sensitive_items"] == 1


def test_universal_search_and_tool_registry(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    client.post(
        "/api/v2/evidence",
        json={"node_type": "research", "title": "Pesquisa Aurora"},
    )

    search = client.get("/api/v2/search", params={"query": "Aurora"})
    tools = client.get("/api/v2/copilot/tools")

    assert search.json()["data"][0]["entity_type"] == "evidence"
    tool_ids = {tool["tool_id"] for tool in tools.json()["data"]}
    assert "create_task" in tool_ids
    assert "submit_application" not in tool_ids


def test_a_portfolio_project_can_be_corrected_and_removed(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    made = client.post(
        "/api/v2/portfolio",
        json={"title": "Horta", "type": "teaching", "tools": ["Planilha"], "source_refs": ["cv:1"]},
    ).json()["data"]
    path = f"/api/v2/portfolio/{made['portfolio_item_id']}"

    edited = client.put(path, json={"title": "Horta do bairro", "type": "teaching"}).json()["data"]
    assert edited["title"] == "Horta do bairro"
    kept = ("created_at", "tools", "source_refs", "review_status")
    assert [edited[key] for key in kept] == [made[key] for key in kept]

    assert client.delete(path).status_code == 200
    assert client.get("/api/v2/portfolio").json()["data"] == []
    assert client.delete(path).status_code == 404
    assert client.put(path, json={"title": "x", "type": "teaching"}).status_code == 404


def test_undo_does_not_delete_the_reminder_a_person_linked_to_the_task(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    proposal_id = _approved_task(client)
    executed = client.post(f"/api/v2/approvals/{proposal_id}/execute").json()["data"]
    saved = client.post(
        "/api/v1/career/reminders",
        json={
            "task_id": executed["result"]["task_id"],
            "title": "Lembrete criado por mim",
            "remind_at": "2027-01-05T12:00:00Z",
        },
    )

    undone = client.post(f"/api/v2/approvals/{proposal_id}/undo")

    assert saved.status_code == 201
    assert undone.status_code == 409
    assert undone.json()["error"]["message"] == (
        "Você ligou um lembrete a esta tarefa, e desfazer apagaria os dois. Nada foi mudado."
    )
    assert len(client.get("/api/v1/career/tasks").json()["data"]) == 1
    assert len(client.get("/api/v1/career/reminders").json()["data"]) == 1
    [proposal] = client.get("/api/v2/approvals").json()["data"]
    assert proposal["status"] == "executed"


def test_a_database_in_use_by_another_program_is_said_as_such(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    proposal_id = _approved_task(client)
    execute = f"/api/v2/approvals/{proposal_id}/execute"
    with closing(sqlite3.connect(tmp_path / "sotuhire.db")) as other:
        other.execute("BEGIN IMMEDIATE")
        busy = client.post(execute)
        other.rollback()

    assert busy.status_code == 503
    assert busy.json()["error"] == {
        "code": "store_busy",
        "message": "Os dados locais estão em uso por outro processo. Tente de novo em instantes.",
        "details": {},
    }
    assert client.post(execute).status_code == 200


def _approved_task(client) -> str:
    proposal = client.post(
        "/api/v2/approvals",
        json={"tool_id": "create_task", "input": {"title": "Revisar portfólio"}, "reason": "x"},
    )
    proposal_id = proposal.json()["data"]["proposal_id"]
    client.post(f"/api/v2/approvals/{proposal_id}/approve")
    return proposal_id
