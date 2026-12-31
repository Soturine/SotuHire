"""The real google-genai SDK against a server on this computer: what is sent and what is understood.

No request reaches Google. It proves that an SDK update keeps the contract, not how Gemini answers.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest
from modules.ai.model_catalog import _fetch_gemini_models
from modules.ai.prompt_loader import default_prompt_registry
from modules.ai.provider_errors import ProviderCallError
from modules.ai.providers import GeminiProvider

pytest.importorskip("google.genai")


def _error(code: int, status: str, message: str, **detail: str) -> tuple[int, object]:
    return code, {
        "error": {"code": code, "status": status, "message": message, "details": [detail]}
    }


def _text(text: str, finish: str = "STOP") -> tuple[int, object]:
    content = {"role": "model", "parts": [{"text": text}]}
    return 200, {"candidates": [{"content": content, "finishReason": finish}]}


READING = '{"requirement":1,"line":1,"link":"same","who":"candidate","when":"done_or_current","depth":"practice"}'


class _Gemini(ThreadingHTTPServer):
    daemon_threads = True
    answer: tuple[int, object] | str = _text(f'{{"readings":[{READING}]}}')
    seen: list[tuple[str, dict[str, Any]]]

    def handle_error(self, request: object, client_address: object) -> None:
        """A client that gave up is part of these tests."""


class _Handler(BaseHTTPRequestHandler):
    @property
    def gemini(self) -> _Gemini:
        assert isinstance(self.server, _Gemini)
        return self.server

    def log_message(self, format: str, *args: object) -> None: ...

    def do_GET(self) -> None:
        self.gemini.seen.append((self.path, {}))
        self._send(200, {"models": [{"name": "models/gemini-x"}]})

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        self.gemini.seen.append((self.path, body))
        answer = self.gemini.answer
        if answer == "slow":
            time.sleep(3)
        elif not isinstance(answer, str):
            self._send(*answer)
        self.close_connection = True

    def _send(self, code: int, body: object) -> None:
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


@pytest.fixture
def gemini(monkeypatch: pytest.MonkeyPatch) -> Iterator[_Gemini]:
    server = _Gemini(("127.0.0.1", 0), _Handler)
    server.seen = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr("modules.ai.setup.MINIMUM_SERVER_TIMEOUT_SECONDS", 1)
    monkeypatch.setattr("modules.ai.setup.remaining_ai_seconds", lambda: 1)
    yield server
    server.shutdown()
    server.server_close()


def _ask() -> Any:
    provider = GeminiProvider(api_key="local-test", model="gemini-x", sleeper=lambda _: None)
    spec = default_prompt_registry().get("requirement_review_v1")
    return provider.generate_structured(spec, {"requirements": "1. Caixa", "lines": "1. Caixa"})


def test_what_is_sent(gemini: _Gemini) -> None:
    assert _ask().readings[0].line == 1
    path, body = gemini.seen[0]
    config = body["generationConfig"]
    assert path == "/v1beta/models/gemini-x:generateContent"
    assert "readings" in config["responseJsonSchema"]["properties"]
    assert config["responseMimeType"] == "application/json"
    assert list(config["thinkingConfig"].values()) == [0]

    assert [model.id for model in _fetch_gemini_models("local-test")] == ["gemini-x"]
    assert gemini.seen[-1][0].startswith("/v1beta/models")


def test_no_line_speaks_to_it_is_an_answer(gemini: _Gemini) -> None:
    gemini.answer = _text('{"readings":[]}')
    assert _ask().readings == []
    assert len(gemini.seen) == 1


@pytest.mark.parametrize(
    ("answer", "category", "calls"),
    [
        (_error(400, "INVALID_ARGUMENT", "API key not valid."), "AUTHENTICATION", 1),
        (_error(403, "PERMISSION_DENIED", "No access."), "PERMISSION", 1),
        (_error(404, "NOT_FOUND", "No such model."), "MODEL_NOT_FOUND", 1),
        (_error(429, "RESOURCE_EXHAUSTED", "Quota exceeded."), "INSUFFICIENT_QUOTA", 1),
        (_error(429, "RESOURCE_EXHAUSTED", "Quota exceeded.", retryDelay="0.1s"), "RATE_LIMIT", 2),
        (_error(503, "UNAVAILABLE", "Overloaded."), "MODEL_UNAVAILABLE", 2),
        ((200, {"promptFeedback": {"blockReason": "SAFETY"}}), "SAFETY_BLOCK", 1),
        (_text("", finish="SAFETY"), "SAFETY_BLOCK", 1),
        (_text('{"readings":[', finish="MAX_TOKENS"), "TRUNCATED_RESPONSE", 2),
        ((200, {"candidates": [{"finishReason": "STOP"}]}), "EMPTY_RESPONSE", 2),
        ("slow", "TIMEOUT", None),
        ("drop", "NETWORK", 2),
    ],
)
def test_each_failure_is_told_apart(
    gemini: _Gemini, answer: tuple[int, object] | str, category: str, calls: int | None
) -> None:
    gemini.answer = answer
    with pytest.raises(ProviderCallError) as failure:
        _ask()
    assert failure.value.error.category == category
    assert calls is None or len(gemini.seen) == calls
