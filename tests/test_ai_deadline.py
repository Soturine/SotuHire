"""A slow or silent provider never costs the person the local answer that is already there."""

from __future__ import annotations

import socket
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from apps.api.config import ApiSettings
from apps.api.main import create_app
from apps.api.middleware import local_security
from fastapi.testclient import TestClient
from modules.ai.deadline import (
    AI_SHARE_OF_REQUEST,
    AiDeadlineExceeded,
    ai_deadline,
    call_with_deadline,
    can_wait,
    remaining_ai_seconds,
)
from modules.ai.prompt_loader import default_prompt_registry
from modules.ai.provider_errors import ProviderCallError, ProviderErrorCategory
from modules.ai.providers.openai_provider import OpenAIProvider
from tests.ai_stubs import PROVIDERS, enable_ai, record_requests
from tests.api_test_helpers import TEST_API_TOKEN, authenticated_test_client

JOB = "Vaga: Cozinheiro\nRequisitos:\n- cozinha industrial"
RESUME = {"resume_text": "Ana Ficticia. cozinha industrial", "job_text": JOB}
TAILOR = {"target_role": "Cozinheiro", "job_text": JOB, "evidence_text": "cozinha"}


@pytest.fixture
def silent_server(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[socket.socket]]:
    """Accepts connections and never answers, for the three real transports."""
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(20)
    url = f"http://127.0.0.1:{server.getsockname()[1]}"
    connections: list[socket.socket] = []

    def accept() -> None:
        while True:
            try:
                connections.append(server.accept()[0])
            except OSError:
                return

    threading.Thread(target=accept, daemon=True).start()
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", url)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", url)
    real = urllib.request.urlopen

    def redirected(request: Any, **options: Any) -> Any:
        request.full_url = f"{url}/v1/responses"
        return real(request, **options)

    monkeypatch.setattr("modules.ai.providers.openai_provider.urllib.request.urlopen", redirected)
    yield connections
    for connection in connections:
        connection.close()
    server.close()


LIMIT = 16
AI_SECONDS = 4  # the other 12 are for the runner's disk, which once took over 2 s to save one row


@pytest.fixture(autouse=True)
def short_ai_share(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(local_security, "AI_SHARE_OF_REQUEST", AI_SECONDS / LIMIT)


def _first_use(client: TestClient) -> None:
    """Create the database before the clock counts: on a busy Windows disk that alone took over 2 s."""
    assert client.post("/api/v1/resume/tailor", json=TAILOR).status_code == 200


def _client(limit: float) -> TestClient:
    return authenticated_test_client(
        create_app(ApiSettings(installation_token=TEST_API_TOKEN, request_timeout_seconds=limit))
    )


@pytest.mark.parametrize("provider", PROVIDERS)
def test_a_provider_that_never_answers_leaves_the_local_result(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    silent_server: list[socket.socket],
    provider: str,
) -> None:
    if provider != "openai":
        pytest.importorskip({"gemini": "google.genai", "anthropic": "anthropic"}[provider])
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = _client(LIMIT)
    _first_use(client)
    enable_ai(provider)

    answer = client.post("/api/v1/ats/analyze", json=RESUME)

    assert answer.status_code == 200, answer.text  # at LIMIT the route itself answers 504
    data = answer.json()["data"]
    assert data["provider_used"] == "local"
    assert data["fallback_used"] is True
    assert data["report"]["adherence"]
    assert len(silent_server) == 1  # match used the budget: ATS did not start a second paid call


def test_the_route_limit_is_not_what_ends_the_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    client = _client(LIMIT)
    _first_use(client)
    enable_ai("openai")
    calls: list[float] = []

    def slow(_self: OpenAIProvider, _body: dict[str, Any]) -> dict[str, Any]:
        calls.append(remaining_ai_seconds())
        time.sleep(LIMIT + 3)
        return {"output_text": "{}", "status": "completed"}

    monkeypatch.setattr(OpenAIProvider, "_execute_request", slow)

    answer = client.post("/api/v1/resume/tailor", json=TAILOR)

    assert answer.status_code == 200, answer.text
    assert answer.json()["data"]["provider_used"] == "local"
    assert len(calls) == 1 and calls[0] <= AI_SECONDS


def test_the_product_leaves_five_seconds_to_answer_without_the_ai() -> None:
    limit = ApiSettings(installation_token=TEST_API_TOKEN).request_timeout_seconds
    assert limit * (1 - AI_SHARE_OF_REQUEST) >= 5 - 1e-9


def test_a_call_is_given_up_on_time_even_if_the_transport_ignores_it() -> None:
    started = time.monotonic()
    with ai_deadline(1.2), pytest.raises(AiDeadlineExceeded):
        call_with_deadline(lambda: time.sleep(5))
    assert time.monotonic() - started < 3


def test_a_nested_budget_only_shortens_and_errors_pass_through() -> None:
    with ai_deadline(5):
        with ai_deadline(50):
            assert remaining_ai_seconds() <= 5
        with ai_deadline(2):
            assert remaining_ai_seconds() <= 2
            assert not can_wait(1.5)
        assert can_wait(1.5)
    assert remaining_ai_seconds() > 50

    def fail() -> None:
        raise LookupError("do provedor")

    with pytest.raises(LookupError, match="do provedor"):
        call_with_deadline(fail)


def test_a_long_retry_after_is_not_waited_for() -> None:
    waits: list[float] = []
    calls: list[object] = []

    def busy(body: dict[str, Any]) -> dict[str, Any]:
        calls.append(body)
        raise urllib.error.HTTPError(
            "https://example.invalid",
            429,
            "busy",
            {"retry-after": "20"},  # type: ignore[arg-type]
            None,
        )

    provider = OpenAIProvider(api_key="ficticia", transport=busy, sleeper=waits.append)
    with ai_deadline(5), pytest.raises(ProviderCallError):
        provider.ping()

    assert (len(calls), waits) == (1, [])


@pytest.mark.parametrize("provider", PROVIDERS)
@pytest.mark.parametrize("empty", ["{}", '{"suggested_bullets": [], "warnings": []}'])
def test_an_empty_answer_is_not_presented_as_an_analysis_by_ai(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, provider: str, empty: str
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    enable_ai(provider)
    sent = record_requests(monkeypatch, empty)
    client = _client(30)

    tailor = client.post("/api/v1/resume/tailor", json=TAILOR)

    data = tailor.json()["data"]
    assert (data["provider_used"], data["analysis_mode"]) == ("local", "fallback")
    assert len(sent) == 1  # nor is a second call paid to "repair" it


def test_the_error_of_an_empty_answer_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    record_requests(monkeypatch, "{}")
    with pytest.raises(ProviderCallError) as failure:
        OpenAIProvider(api_key="ficticia").generate_structured(
            default_prompt_registry().get("resume_tailor_v1"), {}
        )
    assert failure.value.error.category is ProviderErrorCategory.EMPTY_RESPONSE
