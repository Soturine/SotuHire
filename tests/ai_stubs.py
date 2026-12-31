"""Provider stubs at the transport: the app's own code runs up to the point where text would leave."""

from __future__ import annotations

import json
import urllib.request
from typing import Any

import pytest
from apps.api.schemas.settings import AiSettingsUpdateRequest
from apps.api.services.ai_settings import save_ai_settings
from modules.ai.providers.anthropic_provider import AnthropicProvider
from modules.ai.providers.gemini_provider import GeminiProvider
from modules.ai.providers.openai_provider import OpenAIProvider

PROVIDERS = ("openai", "anthropic", "gemini")


def enable_ai(provider: str, *, memory: bool = False) -> None:
    save_ai_settings(
        AiSettingsUpdateRequest(
            provider=provider,  # type: ignore[arg-type]
            model="",
            api_key="fictional-key-000",
            preset="complete",
            use_ai=True,
            allow_memory_context=memory,
        )
    )


def record_requests(monkeypatch: pytest.MonkeyPatch, answer: object) -> list[str]:
    """Answer every request with `answer` (JSON) and return the list of what was sent."""
    sent: list[str] = []
    text = answer if isinstance(answer, str) else json.dumps(answer)

    class GeminiAnswer:
        parsed = None
        candidates: list[Any] = []
        usage_metadata = None
        response_id = ""

    GeminiAnswer.text = text  # type: ignore[attr-defined]

    def openai(_self: Any, body: Any) -> dict[str, Any]:
        sent.append(json.dumps(body, ensure_ascii=False, default=str))
        return {"output_text": text, "status": "completed"}

    def anthropic(_self: Any, body: Any) -> dict[str, Any]:
        sent.append(str(body))
        return {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}

    def gemini(_self: Any, contents: Any, _config: Any) -> Any:
        sent.append(str(contents))
        return GeminiAnswer()

    monkeypatch.setattr(OpenAIProvider, "_execute_request", openai)
    monkeypatch.setattr(AnthropicProvider, "_execute", anthropic)
    monkeypatch.setattr(GeminiProvider, "_execute_request", gemini)
    return sent


def send_everything_to(url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """The three paid providers call this address, on this computer, instead of their own."""
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", url)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", url)
    real = urllib.request.urlopen

    def redirected(request: Any, **options: Any) -> Any:
        request.full_url = f"{url}/v1/responses"
        return real(request, **options)

    monkeypatch.setattr("modules.ai.providers.openai_provider.urllib.request.urlopen", redirected)
