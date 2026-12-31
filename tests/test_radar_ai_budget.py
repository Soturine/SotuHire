"""The Radar spends a bounded number of AI calls and says how many jobs were left without one."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest
from apps.api.config import ApiSettings
from apps.api.main import create_app
from fastapi.testclient import TestClient
from modules.ai import deadline
from modules.ai.providers.openai_provider import OpenAIProvider
from modules.radar import service as radar_service
from modules.radar.service import JobRadarService
from modules.scraping.schemas import CollectionResult, ScrapedOpportunity
from tests.ai_stubs import enable_ai, record_requests
from tests.api_test_helpers import TEST_API_TOKEN, authenticated_test_client

EXPLANATION = {"summary": "Boa vaga", "match_reasons": ["Cozinha industrial"]}


def _client(
    monkeypatch: pytest.MonkeyPatch, *, jobs: int, limit: float = 30, description: str = ""
) -> TestClient:
    def collect(_self: JobRadarService, sources: list[Any]) -> list[CollectionResult]:
        return [
            CollectionResult(
                source=radar_service._scraping_source(source),
                opportunities=[
                    ScrapedOpportunity(
                        source=source.name,
                        title="Cozinheiro" if index == jobs - 1 else f"Vaga {index}",
                        company=f"Empresa {index}",
                        description=description or f"vaga ficticia {index}",
                        source_url=f"https://feed.example.com/{index}",
                        content_hash=str(index),
                    )
                    for index in range(jobs)
                ],
            )
            for source in sources
        ]

    monkeypatch.setattr(JobRadarService, "_collect_sources", collect)
    client = authenticated_test_client(
        create_app(ApiSettings(installation_token=TEST_API_TOKEN, request_timeout_seconds=limit))
    )
    source = {
        "name": "Feed",
        "source_type": "public_feed",
        "url": "https://feed.example.com/rss",
        "max_results": 50,
    }
    assert client.post("/api/v1/radar/sources", json=source).status_code < 300
    return client


def _run(client: TestClient) -> dict[str, Any]:
    answer = client.post("/api/v1/radar/run", json={"use_ai": True, "keywords": ["cozinheiro"]})
    assert answer.status_code == 200, answer.text
    return answer.json()["data"]


@pytest.fixture(autouse=True)
def _data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    enable_ai("openai")


def test_only_the_best_new_jobs_are_explained(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = record_requests(monkeypatch, EXPLANATION)

    data = _run(_client(monkeypatch, jobs=30))

    assert len(sent) == 10
    assert len(data["results"]) == 30
    explained = [item for item in data["results"] if item["analysis_mode"] == "ai"]
    assert len(explained) == 10
    assert "Cozinheiro" in [item["title"] for item in explained]  # collected last, matches best
    assert (
        "A IA explicou 10 de 30 vagas novas, começando pelas mais compatíveis. "
        "Outras 20 ficaram só com a análise local."
    ) in data["run"]["warnings"]


def test_the_run_answers_in_time_with_every_job_saved(monkeypatch: pytest.MonkeyPatch) -> None:
    """The clock runs ahead 8 s in each answer, so a slow computer does not change the count."""
    calls: list[int] = []
    real = time.monotonic
    monkeypatch.setattr(deadline.time, "monotonic", lambda: real() + 8 * len(calls))

    def slow(_self: OpenAIProvider, _body: dict[str, Any]) -> dict[str, Any]:
        calls.append(1)
        return {"output_text": json.dumps(EXPLANATION), "status": "completed"}

    monkeypatch.setattr(OpenAIProvider, "_execute_request", slow)
    client = _client(monkeypatch, jobs=30, limit=30)

    data = _run(client)

    assert 1 <= len(calls) <= 4
    assert len(data["results"]) == 30
    assert data["run"]["metadata"]["ai_explained"] == len(calls)
    assert client.get("/api/v1/radar/results?limit=1").json()["data"]["total"] == 30


def test_a_provider_that_keeps_failing_is_not_asked_again(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = record_requests(monkeypatch, "{}")

    data = _run(_client(monkeypatch, jobs=30))

    assert len(sent) == 2
    assert data["run"]["metadata"]["ai_explained"] == 0


def test_a_vacancy_that_mentions_api_keys_is_explained_like_any_other(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent = record_requests(monkeypatch, EXPLANATION)
    leaked = "sk-" + "proj-Ficticia0123456789abcdef"

    data = _run(
        _client(monkeypatch, jobs=1, description=f"Integre com o header api_key. Ex.: {leaked}")
    )

    assert data["results"][0]["analysis_mode"] == "ai"
    assert "header api_key" in sent[0]
    assert leaked not in sent[0]
