import json
from pathlib import Path

from modules.local_api.compatibility import MAX_TESTED_EXTENSION_VERSION


def test_extension_has_local_theme_locale_and_help() -> None:
    manifest = json.loads(Path("browser-extension/manifest.json").read_text(encoding="utf-8"))
    popup = Path("browser-extension/popup.html").read_text(encoding="utf-8")
    runtime = Path("browser-extension/popup.js").read_text(encoding="utf-8")

    assert manifest["version"] == MAX_TESTED_EXTENSION_VERSION
    assert 'id="ui-locale"' in popup
    assert 'id="ui-theme"' in popup
    assert 'id="help"' in popup
    assert "uiPreferences" in runtime
    assert "chrome.storage.local.set({ uiPreferences })" in runtime
    assert "data-theme" not in popup
