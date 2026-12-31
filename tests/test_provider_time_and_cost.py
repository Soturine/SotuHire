"""A provider is not paid twice for one request, and is not waited for past the time of the answer.

Every request goes to a server on this computer through the real transports. No provider is called.
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.request
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from apps.api.config import ApiSettings
from apps.api.main import create_app
from apps.api.services import ai_settings
from modules.ai.deadline import remaining_ai_seconds
from modules.ai.prompt_loader import default_prompt_registry
from modules.ai.provider_errors import ProviderCallError
from modules.ai.providers.anthropic_provider import AnthropicProvider
from modules.ai.providers.gemini_provider import GeminiProvider
from modules.ai.providers.openai_provider import OpenAIProvider
from modules.ai.requirement_review import failure_text
from modules.local_api import app as companion
from tests.ai_stubs import PROVIDERS, enable_ai
from tests.api_test_helpers import TEST_API_TOKEN, authenticated_test_client

SPEC = default_prompt_registry().get("requirement_review_v1")
PAID = {"gemini": GeminiProvider, "openai": OpenAIProvider, "anthropic": AnthropicProvider}
TAILOR = {"target_role": "Cozinheiro", "job_text": "Requisitos:\n- cozinha", "evidence_text": "x"}


class _Provider(ThreadingHTTPServer):
    """Counts what reached it: a request that arrived may have been charged."""

    daemon_threads = True
    status = 200
    answer: object = {}
    headers: dict[str, str] = {}
    drop = False
    trickle = 0.0
    received: list[str]

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}"

    def handle_error(self, request: object, client_address: object) -> None:
        """A client that gave up is part of these tests."""


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None: ...

    def do_POST(self) -> None:
        server = self.server
        assert isinstance(server, _Provider)
        server.received.append(
            self.rfile.read(int(self.headers["content-length"])).decode("utf-8", "replace")
        )
        self.close_connection = True
        if server.drop:
            return
        raw = json.dumps(server.answer).encode()
        self.send_response(server.status)
        for name, value in server.headers.items():
            self.send_header(name, value)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw) + (100 if server.trickle else 0)))
        self.end_headers()
        until = time.monotonic() + server.trickle
        while time.monotonic() < until:  # one byte now and then keeps a read timeout from ending it
            self.wfile.write(b" ")
            self.wfile.flush()
            time.sleep(0.2)
        self.wfile.write(raw)


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[_Provider]:
    http = _Provider(("127.0.0.1", 0), _Handler)
    http.received = []
    threading.Thread(target=http.serve_forever, daemon=True).start()
    _send_everything_to(http.url, monkeypatch)
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    yield http
    http.shutdown()
    http.server_close()


def _send_everything_to(url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", url)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", url)
    real = urllib.request.urlopen

    def redirected(request: Any, **options: Any) -> Any:
        request.full_url = f"{url}/v1/responses"
        return real(request, **options)

    monkeypatch.setattr("modules.ai.providers.openai_provider.urllib.request.urlopen", redirected)


def _ask(provider: str) -> tuple[ProviderCallError | Exception, list[float]]:
    if provider != "openai":
        pytest.importorskip({"gemini": "google.genai", "anthropic": "anthropic"}[provider])
    pauses: list[float] = []
    client = PAID[provider](api_key="ficticia", sleeper=pauses.append)
    with pytest.raises(Exception) as failure:  # noqa: PT011 - the kind is what each test checks
        client.generate_structured(SPEC, {"requirements": "1. Caixa", "lines": "1. Caixa"})
    error = failure.value
    assert isinstance(error, Exception)
    return error, pauses


@pytest.mark.parametrize("provider", PROVIDERS)
@pytest.mark.parametrize("status", [504, 524])
def test_a_gateway_that_gave_up_is_not_asked_again(
    server: _Provider, provider: str, status: int
) -> None:
    """The gateway stopped waiting; the model may have answered, and charged, all the same."""
    server.status = status
    server.answer = {"error": {"code": status, "message": "upstream", "status": "X"}}

    error, pauses = _ask(provider)

    assert isinstance(error, ProviderCallError)
    assert error.error.category == "TIMEOUT"
    assert (len(server.received), pauses) == (1, [])


@pytest.mark.parametrize("provider", PROVIDERS)
def test_a_connection_lost_after_the_request_is_not_repeated(
    server: _Provider, provider: str
) -> None:
    server.drop = True

    error, pauses = _ask(provider)

    assert isinstance(error, ProviderCallError)
    assert (len(server.received), pauses) == (1, [])


@pytest.mark.parametrize("provider", PROVIDERS)
def test_what_never_left_this_computer_is_tried_again(
    monkeypatch: pytest.MonkeyPatch, provider: str
) -> None:
    """Nobody listens on this port: nothing was sent, so nothing can have been charged."""
    unused = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    url = f"http://127.0.0.1:{unused.server_port}"
    unused.server_close()
    _send_everything_to(url, monkeypatch)

    error, pauses = _ask(provider)

    assert isinstance(error, ProviderCallError)
    assert error.error.category == "NETWORK"
    assert len(pauses) == 1


@pytest.mark.parametrize("provider", PROVIDERS)
def test_a_refusal_before_the_work_is_still_tried_again(server: _Provider, provider: str) -> None:
    server.status = 503
    server.answer = {"error": {"code": 503, "message": "overloaded", "status": "UNAVAILABLE"}}

    _, pauses = _ask(provider)

    assert (len(server.received), len(pauses)) == (2, 1)


@pytest.mark.parametrize("provider", PROVIDERS)
def test_a_connection_test_ends_when_the_person_is_told(
    server: _Provider, monkeypatch: pytest.MonkeyPatch, provider: str
) -> None:
    """It used to say "failed" and go on in the background, with a second request to the provider."""
    if provider != "openai":
        pytest.importorskip({"gemini": "google.genai", "anthropic": "anthropic"}[provider])
    monkeypatch.setattr(ai_settings, "AI_TEST_TIMEOUT_SECONDS", 3)
    server.status = 429
    server.headers = {"retry-after": "4"}
    server.answer = {"error": {"code": 429, "message": "Please retry in 4s", "status": "X"}}
    enable_ai(provider)
    client = authenticated_test_client(create_app(ApiSettings(installation_token=TEST_API_TOKEN)))

    tested = client.post("/api/v1/settings/ai/test", json={"provider": provider}).json()["data"]
    told = len(server.received)
    time.sleep(3.5)

    assert tested["success"] is False
    assert (told, len(server.received)) == (1, 1)


@pytest.mark.parametrize(("provider", "charges"), [("gemini", True), ("ollama", False)])
def test_a_late_paid_provider_is_said_to_have_maybe_charged(provider: str, charges: bool) -> None:
    text = failure_text(provider, TimeoutError())

    assert "não respondeu a tempo" in text
    assert ("pode ter cobrado" in text) is charges


def _local_server(url: str, limit: float) -> Any:
    client = authenticated_test_client(
        create_app(ApiSettings(installation_token=TEST_API_TOKEN, request_timeout_seconds=limit))
    )
    # Creates the database before the clock counts.
    assert client.post("/api/v1/resume/tailor", json=TAILOR).status_code == 200
    settings = {
        "provider": "lm_studio",
        "model": "small-model",
        "endpoint": f"{url}/v1",
        "use_ai": True,
    }
    assert client.post("/api/v1/settings/ai", json=settings).status_code == 200
    return client


def test_a_slow_model_on_this_computer_does_not_cost_the_local_answer(server: _Provider) -> None:
    server.trickle = 20
    client = _local_server(server.url, 9)

    answer = client.post("/api/v1/resume/tailor", json=TAILOR)

    assert answer.status_code == 200, answer.text
    data = answer.json()["data"]
    assert (data["provider_used"], data["analysis_mode"]) == ("local", "fallback")
    assert len(server.received) == 1


@pytest.mark.parametrize("empty", ["{}", '{"suggested_bullets": [], "warnings": []}'])
def test_an_empty_answer_of_a_local_model_is_not_presented_as_ai(
    server: _Provider, empty: str
) -> None:
    server.answer = {"choices": [{"message": {"content": empty}}]}
    client = _local_server(server.url, 30)

    data = client.post("/api/v1/resume/tailor", json=TAILOR).json()["data"]

    assert len(server.received) == 1
    assert (data["provider_used"], data["analysis_mode"]) == ("local", "fallback")


def test_a_closed_local_server_leaves_the_wishlist_draft_of_the_rules(server: _Provider) -> None:
    client = _local_server("http://127.0.0.1:9", 30)

    answer = client.post("/api/v1/radar/wishlists/draft", json={"free_text": "vaga de cozinheiro"})

    assert answer.status_code == 200, answer.text
    data = answer.json()["data"]
    assert (data["provider_used"], data["analysis_mode"]) == ("local", "fallback")


def test_the_companion_starts_no_paid_call_after_the_extension_gave_up(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Reading GitHub may take longer than the extension waits; the person then asks again."""
    sent: list[object] = []
    left: list[float] = []

    class SlowGitHub:
        def analyze_repository(self, _request: object) -> dict[str, object]:
            left.append(remaining_ai_seconds())
            time.sleep(1.2)
            provider = OpenAIProvider(
                api_key="ficticia", transport=lambda body: sent.append(body) or {}
            )
            with pytest.raises(ProviderCallError):
                provider.ping()
            return {}

    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    service = companion.LocalCompanionService(app_bridge=SlowGitHub())  # type: ignore[arg-type]
    extension = uuid4().hex
    local = companion.LocalCompanionApp(service, token=extension)
    body = json.dumps(
        {"project": {"url": "https://github.com/a/b", "page_type": "github_repo"}}
    ).encode()
    script = Path("browser-extension/background.js").read_text(encoding="utf-8")
    waits = re.search(r"COMPANION_TIMEOUT_MS = ([\d_]+)", script)
    assert waits
    assert int(waits[1]) / 1000 - 10 >= companion.AI_SECONDS_PER_REQUEST
    monkeypatch.setattr(companion, "AI_SECONDS_PER_REQUEST", 2.0)

    status, answer = local.handle("POST", "/github/repo/analyze", body=body, token=extension)

    assert status == 200, answer
    assert left[0] <= 2
    assert sent == []
