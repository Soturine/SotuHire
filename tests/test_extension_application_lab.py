from pathlib import Path


def _popup() -> tuple[str, str]:
    root = Path("browser-extension")
    return (
        (root / "popup.js").read_text(encoding="utf-8"),
        (root / "popup.html").read_text(encoding="utf-8"),
    )


def test_the_lab_and_the_studio_open_with_identifiers_only() -> None:
    popup, html = _popup()

    for action, page in (
        ("prepare-application", "/application-lab"),
        ("resume-studio", "/resume-studio"),
    ):
        assert f'data-action="{action}"' in html
        assert f'"{action}": () => openVacancyIn("{page}"' in popup
    flow = popup.split("async function openVacancyIn(", maxsplit=1)[1].split(
        "async function saveKey()", maxsplit=1
    )[0]
    assert 'sendOrQueue("/capture/job", capture' in flow
    assert "chrome.tabs.create" in flow
    address = flow.split("const target =", maxsplit=1)[1]
    assert "capture_id: saved.capture_id" in address
    assert "job_snapshot_id: saved.snapshot_id" in address
    for private in ("visible_text", "profile_summary", "resume_text", "capture.", "job_text"):
        assert private not in address


def test_what_cannot_be_sent_is_kept_with_a_stable_key() -> None:
    popup, _html = _popup()
    background = Path("browser-extension/background.js").read_text(encoding="utf-8")

    assert "pendingCompanionActions" in popup
    assert "queuePendingAction(path, body, label)" in popup
    assert "queueRuntime.idempotencyKey(path, body)" in popup
    assert '"X-SotuHire-Idempotency-Key"' in background
