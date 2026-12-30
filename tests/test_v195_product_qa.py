import json
import re
from pathlib import Path

from modules.local_api.compatibility import MAX_TESTED_EXTENSION_VERSION

ROOT = Path(__file__).resolve().parents[1]


def _read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


def test_release_versions_are_aligned_and_extension_is_independent():
    manifest = json.loads(_read("browser-extension/manifest.json"))
    web_package = json.loads(_read("apps/web/package.json"))

    assert manifest["version"] == MAX_TESTED_EXTENSION_VERSION
    assert web_package["version"] == "2.1.0"
    assert 'version = "2.1.0"' in _read("pyproject.toml")
    assert 'APP_VERSION = "2.1.0"' in _read("modules/core/version.py")
    assert "https://generativelanguage.googleapis.com/*" in manifest.get("host_permissions", [])
    assert "https://api.openai.com/*" in manifest.get("host_permissions", [])

    extension_source = "\n".join(
        _read(path)
        for path in [
            "browser-extension/popup.html",
            "browser-extension/popup.js",
            "browser-extension/github_injected.js",
        ]
    )
    assert "sotuhireExtensionSecret_" not in extension_source
    assert "GEMINI_API_KEY" not in extension_source
    assert "generativelanguage.googleapis.com" not in extension_source
    assert "pendingCompanionActions" in extension_source


def test_demo_has_seven_coherent_personas_and_safe_restore():
    personas = _read("apps/web/src/mocks/personas.ts")
    settings = _read("apps/web/src/routes/settings.tsx")
    persona_ids = re.findall(r'^\s{4}id: "([^"]+)",$', personas, flags=re.MULTILINE)

    assert persona_ids == [
        "engineering-student",
        "nursing",
        "researcher",
        "teacher",
        "career-transition",
        "public-exam",
        "designer",
    ]
    assert "restoreDemoPersona();" in settings
    assert "Restaurar dados de demonstração" in settings
    assert 'mode === "demo"' in settings


def test_release_docs_and_real_walkthrough_assets_are_present():
    required_docs = [
        "docs/02-architecture/v1.9.5-integration-audit-matrix.md",
        "docs/02-architecture/data-lineage-and-deduplication.md",
        "docs/07-development/v1.9.5-product-qa-demo-portfolio.md",
        "docs/07-development/v1.9.5-clean-install-checklist.md",
        "docs/07-development/v1.9.5-manual-acceptance-test.md",
        "docs/09-portfolio/demo-script.md",
        "docs/09-portfolio/portfolio-case-study.md",
        "docs/releases/v1.9.5.md",
        "docs/00-audit/v1.9.6-data-and-integration-audit.md",
        "docs/02-architecture/storage-repository-architecture.md",
        "docs/02-architecture/sqlite-schema-and-migrations.md",
        "docs/02-architecture/application-snapshots.md",
        "docs/02-architecture/backup-restore-and-data-health.md",
        "docs/04-ai/ai-evaluation-plan.md",
        "docs/09-testing/golden-datasets.md",
        "docs/07-development/v1.9.6-data-reliability-migrations-backups.md",
        "docs/07-development/v1.9.6-clean-migration-checklist.md",
        "docs/releases/v1.9.6.md",
    ]
    for relative_path in required_docs:
        assert (ROOT / relative_path).stat().st_size > 300

    capture_script = _read("scripts/capture_web_walkthrough.py")
    web_assets = re.findall(r'"(sotuhire-web-[^"]+\.(?:png|gif))"', capture_script)
    assert len(set(web_assets)) == 21
    for filename in set(web_assets):
        assert (ROOT / "docs/assets/screenshots" / filename).stat().st_size > 10_000

    capture_extension = _read("scripts/capture_extension_screenshots.py")
    extension_assets = re.findall(r'photograph\("([^"]+)"', capture_extension)
    assert len(extension_assets) >= 10
    for filename in extension_assets:
        assert (
            ROOT / "docs/assets/screenshots/extension" / f"{filename}.png"
        ).stat().st_size > 10_000
