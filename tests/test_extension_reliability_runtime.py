from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, cast

import pytest
from modules.local_api import LocalCompanionApp
from modules.local_api.compatibility import MAX_TESTED_EXTENSION_VERSION
from scripts.package_extension import scan_for_secrets


def _run_node(harness: str, *arguments: str) -> dict[str, Any]:
    result = subprocess.run(
        ["node", f"tests/fixtures/extension/{harness}", "browser-extension", *arguments],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def test_queue_runtime_deduplicates_retries_and_exports_safely() -> None:
    result = _run_node("queue_runtime_harness.js")

    assert result == {
        "deduplicated": 1,
        "retryCount": 5,
        "state": "failed",
        "safeExport": True,
        "safeImport": True,
        "stableIdempotency": True,
        "closedCostsNoAttempt": True,
        "personRestartsAGivenUpItem": True,
    }


def test_service_worker_rejects_untrusted_routes_and_privileged_senders() -> None:
    result = _run_node("background_security_harness.js")

    # A crafted path must never turn the loopback URL into another host (token leak).
    assert result["userinfoHost"] is False
    assert result["absoluteUrl"] is False
    assert result["protocolRelative"] is False
    assert result["traversal"] is False
    assert result["unknownRoute"] is False
    assert result["allowedRoute"] is True
    assert result["fetchedHosts"] == ["127.0.0.1:8765"]
    assert result["tokenSentOutsideLoopback"] is False
    # Secrets and pairing are managed only from the extension's own pages.
    assert result["saveKeyFromContentScript"] is False
    assert result["removeKeyFromContentScript"] is False
    assert result["pairFromContentScript"] is False
    assert result["statusFromOtherExtension"] is False
    assert result["statusFromPopup"] is True


def test_content_runtime_prioritizes_nested_schema_org_jobposting() -> None:
    capture = _run_node("content_jobposting_harness.js")

    assert capture["extraction_strategy"] == "schema_org_jobposting"
    assert capture["job_title"] == "Pessoa Desenvolvedora Backend"
    assert capture["company"] == "Empresa Exemplo"
    assert capture["location"] == "Recife, PE, Brasil"
    assert capture["description"] == "Construa APIs Python."
    assert capture["structured_data"]["@type"].endswith("/JobPosting")
    # A vacancy's requirement lines survive the capture; the ATS review reads them by heading.
    assert capture["visible_text"] == "Requisitos\nPython e SQL\nTexto visível"


def test_a_page_listing_several_vacancies_never_captures_the_wrong_one() -> None:
    chosen = _run_node("content_jobposting_harness.js", "several")
    assert (chosen["job_title"], chosen["description"]) == ("Analista de Dados", "SQL")

    none = _run_node("content_jobposting_harness.js", "unrelated")
    assert none["extraction_strategy"] == "semantic_visible_text"
    assert none["job_title"] == "Vagas em Recife"
    assert none["structured_data"] == {}


def test_hostile_json_ld_never_breaks_or_inflates_the_capture() -> None:
    capture = _run_node("content_jobposting_harness.js", "hostile")
    assert capture["job_title"] == "Título em texto"
    assert capture["company"] == ""
    assert not {"baseSalary", "unknownField"} & capture["structured_data"].keys()
    assert len(capture["structured_data"]["identifier"]) == 20_000

    for scenario in ("tooDeep", "tooLarge"):
        fallback = _run_node("content_jobposting_harness.js", scenario)
        assert fallback["extraction_strategy"] == "semantic_visible_text", scenario
        assert "Python e SQL" in fallback["visible_text"]


@pytest.mark.parametrize(
    "secret_value",
    [
        "AIza" + "A" * 28,
        "AQ." + "Ab3dEf6hJk9mNp2Qr5St8VwXyZ0_",
        "sk-" + "C" * 28,
        "sk-" + "proj-" + "D" * 28,
    ],
)
def test_package_secret_scan_rejects_gemini_and_openai_patterns(
    tmp_path: Path, secret_value: str
) -> None:
    extension = tmp_path / "extension"
    shutil.copytree("browser-extension", extension)
    with (extension / "popup.js").open("a", encoding="utf-8") as handle:
        handle.write(f"\n// provider api key: {secret_value}\n")

    with pytest.raises(ValueError, match="Possivel segredo"):
        scan_for_secrets(extension)


def test_package_secret_scan_allows_ordinary_aq_prose(tmp_path: Path) -> None:
    extension = tmp_path / "extension"
    shutil.copytree("browser-extension", extension)
    with (extension / "popup.js").open("a", encoding="utf-8") as handle:
        handle.write("\n// AQ. é apenas uma sigla neste texto.\n")

    scan_for_secrets(extension)


def test_popup_uses_versioned_handshake_contract() -> None:
    popup = Path("browser-extension/popup.js").read_text(encoding="utf-8")
    manifest = json.loads(Path("browser-extension/manifest.json").read_text(encoding="utf-8"))

    assert manifest["version"] == MAX_TESTED_EXTENSION_VERSION
    assert 'path: "/handshake"' in popup
    assert "chrome.runtime.getManifest().version" in popup
    assert "handshake.compatible" in popup
    assert "handshake.warnings" in popup


@pytest.mark.parametrize(
    ("scenario", "expected"),
    [
        ("nested", ["published", "published", "published", "published"]),
        ("unrelated", ["visible", "missing", "missing", "visible"]),
    ],
)
def test_the_popup_is_told_where_each_field_came_from(scenario: str, expected: list[str]) -> None:
    reading = _run_node("content_jobposting_harness.js", scenario, "reading")

    fields = ("job_title", "company", "location", "description")
    assert [reading[name] for name in fields] == expected


def test_companion_handshake_negotiates_current_and_old_extension(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    app = LocalCompanionApp(token="companion-test-token")

    status, current = app.handle(
        "POST",
        "/handshake",
        body=json.dumps({"extension_version": MAX_TESTED_EXTENSION_VERSION}).encode(),
        token="companion-test-token",
    )
    old_status, old = app.handle(
        "POST",
        "/handshake",
        body=b'{"extension_version":"0.8.9"}',
        token="companion-test-token",
    )

    assert status == 200
    assert current["extension_version"] == MAX_TESTED_EXTENSION_VERSION
    assert current["companion_version"] == "2.2.3"
    assert current["compatible"] is True
    capabilities = cast(list[str], current["capabilities"])
    assert "queue.retry" in capabilities
    assert "jobposting.jsonld" in capabilities
    assert "application_lab.open" in capabilities
    assert old_status == 200
    assert old["compatible"] is False
    assert old["warnings"]


def test_companion_replays_idempotent_capture_and_rejects_key_reuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    app = LocalCompanionApp(token="companion-test-token")
    body = json.dumps(
        {
            "url": "https://jobs.example/idempotent",
            "job_title": "Pessoa Engenheira",
            "company": "Empresa Exemplo",
            "description": "Python",
        }
    ).encode()

    first_status, first = app.handle(
        "POST",
        "/capture/job",
        body=body,
        token="companion-test-token",
        idempotency_key="sotuhire-ext-v1-deadbeef",
    )
    replay_status, replay = app.handle(
        "POST",
        "/capture/job",
        body=body,
        token="companion-test-token",
        idempotency_key="sotuhire-ext-v1-deadbeef",
    )
    conflict_status, conflict = app.handle(
        "POST",
        "/capture/job",
        body=body.replace(b"Python", b"Python SQL"),
        token="companion-test-token",
        idempotency_key="sotuhire-ext-v1-deadbeef",
    )

    assert first_status == replay_status == 200
    assert first == replay
    assert conflict_status == 409
    assert conflict["ok"] is False
    assert len(app.service.capture_store.list()) == 1


def test_sotuhire_provider_goes_through_the_paired_companion_and_says_when_it_fell_back() -> None:
    result = _run_node("background_sotuhire_harness.js")

    answered = result["answered"]
    assert (answered["analysis_mode"], answered["provider_used"]) == ("ai", "anthropic")
    assert (answered["overall_score"], answered["run_id"]) == (71, "run-1")
    assert answered["fallback_used"] is False
    assert result["feedback"]["feedback_id"] == "feedback-1"

    # Refused by the Companion, or not asked because the session is gone: the local report, marked
    # as a fallback and with the reason.
    for name, reason in (("refused", "dados ocupados"), ("unpaired", "Pareie")):
        report = result[name]
        assert (report["analysis_mode"], report["fallback_used"]) == ("fallback", True), name
        assert reason in report["fallback_reason"], name
        assert "run_id" not in report, name
    # Only whether SotuHire is open is asked without a session, so "closed" is not called "unpaired".
    unpaired = result["calls"][-result["unpairedCalls"] :]
    assert [(call["path"], call["token"], call["keys"]) for call in unpaired] == [
        ("/health", "", [])
    ]

    paired = result["calls"][: -len(unpaired)]
    paths = [call["path"] for call in paired]
    assert paths == ["/github/repo/analyze", "/ai/feedback", "/github/repo/analyze"]
    assert all(call["token"] == "synthetic-session-token" for call in paired)
    assert "page_text" not in result["calls"][1]["keys"]
