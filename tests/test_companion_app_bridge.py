"""The extension reaches the AI settings, permissions and traces of the web app through the paired
Local Companion (#60): the web app's own API refuses it, because it holds another session."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

import apps.api.services.analysis as analysis
import pytest
from apps.api.services.ai_settings import AiSettingsStore
from apps.api.services.companion import CompanionAppBridge
from modules.ai.feedback import AiFeedbackStore
from modules.github_analyzer.exceptions import GitHubAnalyzerError
from modules.local_api import LocalCompanionApp, LocalCompanionService
from modules.storage.json_recovery import JsonStoreUnavailableError

TOKEN = "companion-test-token"
PROJECT = {
    "url": "https://github.com/example/atlas",
    "owner": "example",
    "repo": "atlas",
    "title": "Atlas",
    "page_type": "github_repo",
    "readme_text": "Install and usage",
    "files_sampled": ["README.md", "src/api.py", "tests/test_api.py"],
    "languages": ["Python"],
}


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> LocalCompanionApp:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))

    def offline(*_: object, **__: object) -> None:
        raise GitHubAnalyzerError("offline")

    monkeypatch.setattr(analysis, "analyze_github_repository", _local_analysis(offline))
    return LocalCompanionApp(LocalCompanionService(app_bridge=CompanionAppBridge()), token=TOKEN)


def _local_analysis(offline: Any) -> Any:
    from modules.github_analyzer import analyze_github_repository

    seen: list[object] = []

    class OfflineClient:
        def __getattr__(self, name: str) -> Any:
            return offline

    def run(url: str, *, provider: object = None, **kwargs: Any) -> Any:
        seen.append(provider)
        return analyze_github_repository(
            url, provider=None, client=cast(Any, OfflineClient()), **kwargs
        )

    run.providers = seen  # type: ignore[attr-defined]
    return run


def _post(app: LocalCompanionApp, path: str, body: dict[str, object], token: str = TOKEN):
    status, payload = app.handle("POST", path, body=json.dumps(body).encode(), token=token)
    return status, cast(dict[str, Any], payload)


def test_the_analysis_carries_a_trace_that_accepts_feedback(app: LocalCompanionApp) -> None:
    status, payload = _post(app, "/github/repo/analyze", {"project": PROJECT})
    assert status == 200, payload
    result = payload["result"]
    assert result["run_id"] and result["provider_used"].startswith("local")

    rating = {
        "run_id": result["run_id"],
        "task_id": result["task_id"],
        "rating": "useful",
        "decision": "accepted",
    }
    status, payload = _post(app, "/ai/feedback", rating)
    assert status == 200, payload
    [saved] = AiFeedbackStore().list(run_id=result["run_id"])
    assert (saved.feedback_id, saved.rating) == (payload["feedback_id"], "useful")

    assert _post(app, "/ai/feedback", {**rating, "run_id": "unknown"})[0] == 404
    assert _post(app, "/ai/feedback", {**rating, "comment": "page text"})[0] == 422


def test_analysis_saves_nothing_to_the_project_history_or_memory(app: LocalCompanionApp) -> None:
    _post(app, "/github/repo/analyze", {"project": PROJECT})
    assert app.service.project_store.list() == []
    assert app.service.memory.store.list_memory_items() == []


@pytest.mark.parametrize(
    ("permissions", "uses_provider"),
    [
        ({}, True),
        ({"allow_extension": False}, False),
        ({"allow_github": False}, False),
    ],
)
def test_the_saved_provider_is_used_only_with_both_permissions(
    app: LocalCompanionApp, permissions: dict[str, bool], uses_provider: bool
) -> None:
    store = AiSettingsStore.from_env()
    store._write_secret(provider="openai", api_key="synthetic-key-not-real")
    store._write_json(
        store.paths.settings,
        {"provider": "openai", "model": "gpt-4.1-mini", "use_ai": True, **permissions},
    )
    status, payload = _post(app, "/github/repo/analyze", {"project": PROJECT})
    assert status == 200, payload
    provider = cast(Any, analysis.analyze_github_repository).providers[-1]
    assert (provider is not None) is uses_provider
    assert payload["result"]["provider_requested"] == "openai"
    assert payload["result"]["fallback_used"] is True  # the stub never lets the provider answer
    assert "synthetic-key-not-real" not in json.dumps(payload)


def test_without_the_app_services_or_the_data_the_answer_says_so(app: LocalCompanionApp) -> None:
    bare = LocalCompanionApp(LocalCompanionService(), token=TOKEN)
    status, payload = _post(bare, "/github/repo/analyze", {"project": PROJECT})
    assert status == 502 and "modules.local_api.server" in payload["message"]

    class Busy:
        def analyze_repository(self, request: object) -> dict[str, object]:
            raise JsonStoreUnavailableError(Path("C:/private/secret.json"))

        def refine_project(self, payload: object, report: Any) -> Any:
            return report

        def save_feedback(self, request: object) -> str:
            return ""

    bare.service.app_bridge = Busy()
    status, payload = _post(bare, "/github/repo/analyze", {"project": PROJECT})
    assert status == 503 and "secret.json" not in payload["message"]
