from pathlib import Path
from typing import Any, cast

from modules.local_api import LocalCompanionApp, LocalCompanionService
from modules.memory import CareerMemory, MemoryStore
from modules.portfolio import (
    ProjectAnalysisPayload,
    ProjectAnalysisStore,
    analyze_project,
    enhance_project_report,
)

TOKEN = "companion-test-token"


def test_extension_exposes_standalone_and_connected_project_modes():
    popup = Path("browser-extension/popup.js").read_text(encoding="utf-8")
    html = Path("browser-extension/popup.html").read_text(encoding="utf-8")

    assert "SOTUHIRE_AI_ANALYZE" in popup
    assert "/capture/repo-analysis" in popup
    assert 'data-action="project-standalone"' in html
    # Five buttons promised different things and made this same call.
    assert html.count('data-action="project-') == 2
    assert 'project.provider_used = "local"' in popup
    assert 'use_ai: aiProvider.value === "sotuhire"' in popup
    assert '? "gemini" : "local"' not in popup


def test_connected_project_analysis_saves_memory(tmp_path):
    service = LocalCompanionService(
        memory=CareerMemory(MemoryStore(tmp_path / "memory.jsonl")),
        project_store=ProjectAnalysisStore(tmp_path / "projects.jsonl"),
    )
    app = LocalCompanionApp(service, token=TOKEN)
    body = b'{"url":"https://github.example/example/repo","page_type":"github_repo","title":"Repo","languages":["Python"]}'

    status, payload = app.handle("POST", "/capture/github-repo", body=body, token=TOKEN)
    response = cast(dict[str, Any], payload)

    assert status == 200
    assert cast(dict[str, Any], response["report"])["github_profile_score"] >= 0
    assert service.project_store.list()
    assert service.memory.store.list_memory_items(kind="project_evidence")


def test_looking_at_a_project_saves_nothing(tmp_path):
    service = LocalCompanionService(
        memory=CareerMemory(MemoryStore(tmp_path / "memory.jsonl")),
        project_store=ProjectAnalysisStore(tmp_path / "projects.jsonl"),
    )
    body = b'{"url":"https://example.test/me","page_type":"portfolio","title":"Eu","languages":["Python"]}'

    status, payload = LocalCompanionApp(service, token=TOKEN).handle(
        "POST", "/capture/project-preview", body=body, token=TOKEN
    )

    assert status == 200
    assert cast(dict[str, Any], payload)["report"]["overall_score"] > 0
    assert service.project_store.list() == []
    assert service.memory.store.list_memory_items() == []


def test_connected_gemini_project_analysis_has_local_fallback(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    payload = ProjectAnalysisPayload(
        url="https://github.example/example/repo",
        page_type="github_repo",
        provider_used="gemini",
        languages=["Python"],
    )
    local = analyze_project(payload.model_copy(update={"provider_used": "local"}))

    enhanced = enhance_project_report(payload, local)

    assert enhanced.provider_used == "local"
    assert enhanced.overall_score == local.overall_score
