"""A model on the person's own computer is a provider like any other, without a key."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from tests.api_test_helpers import api_client

READING = {
    "requirement": 1,
    "line": 1,
    "link": "equivalent",
    "who": "candidate",
    "when": "done_or_current",
    "depth": "practice",
}


@pytest.fixture
def server():
    received: list[dict[str, object]] = []

    class Handler(BaseHTTPRequestHandler):
        def _send(self, body: dict[str, object]) -> None:
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self._send({"data": [{"id": "small-model"}]})

        def do_POST(self) -> None:
            received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            name = received[-1]["response_format"]["json_schema"]["name"]  # type: ignore[index]
            answer = {"readings": [READING]} if name == "requirement_review_v1" else {}
            self._send({"choices": [{"message": {"content": json.dumps(answer)}}]})

        def log_message(self, format: str, *args: object) -> None:
            return

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{http.server_port}/v1", received
    http.shutdown()
    http.server_close()


def _settings(endpoint: str, **changes: object) -> dict[str, object]:
    return {
        "provider": "ollama",
        "model": "small-model",
        "endpoint": endpoint,
        "use_ai": True,
        **changes,
    }


def test_the_chosen_local_model_reads_the_resume(tmp_path: Path, monkeypatch, server) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    endpoint, received = server
    client = api_client()

    saved = client.post("/api/v1/settings/ai", json=_settings(endpoint)).json()["data"]
    assert (saved["provider"], saved["endpoint"], saved["configured"]) == ("ollama", endpoint, True)
    tested = client.post("/api/v1/settings/ai/test", json={}).json()["data"]
    assert tested["success"], tested

    data = client.post(
        "/api/v1/ats/analyze",
        json={"resume_text": "Camareira em hotel", "job_text": "Requisitos:\n- Hotelaria"},
    ).json()["data"]

    adherence = data["report"]["adherence"]
    assert adherence["items"][0]["status"] == "similar"
    assert adherence["meaning"]["provider"] == "ollama"
    assert received[0]["model"] == "small-model"


def test_another_machine_and_a_missing_model_are_refused(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()

    for body in (
        _settings("http://192.168.0.10:11434/v1"),
        _settings("https://example.com/v1"),
        _settings("http://127.0.0.1:11434/v1", model=" "),
    ):
        assert client.post("/api/v1/settings/ai", json=body).status_code == 422
    assert client.get("/api/v1/settings/ai").json()["data"]["provider"] == "local"


def test_a_server_that_is_closed_leaves_the_rules(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = api_client()
    client.post("/api/v1/settings/ai", json=_settings("http://127.0.0.1:9/v1"))

    data = client.post(
        "/api/v1/ats/analyze",
        json={
            "resume_text": "Camareira em hotel",
            "job_text": "Requisitos:\n- Arrumação de quartos",
        },
    ).json()["data"]

    adherence = data["report"]["adherence"]
    assert adherence["items"][0]["status"] == "missing"
    assert adherence["meaning"]["note"].startswith("Ollama não respondeu")


def test_the_resume_page_stays_local_with_ai_on(tmp_path: Path, monkeypatch, server) -> None:
    """The page says that nothing leaves the computer; it used to send the resume for nothing."""
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    endpoint, received = server
    client = api_client()
    client.post("/api/v1/settings/ai", json=_settings(endpoint))

    resume = client.post("/api/v1/resume/extract", json={"resume_text": "Ana\nPython"})
    job = client.post("/api/v1/job/extract", json={"job_text": "Vaga\nRequisitos:\n- Python"})

    assert resume.json()["data"]["analysis_mode"] == "local"
    assert job.status_code == 200, job.text
    assert job.json()["data"]["analysis_mode"] == "local"
    assert received == []
