import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

from modules.local_api.compatibility import MAX_TESTED_EXTENSION_VERSION
from scripts.package_extension import RUNTIME_FILES, package_extension, validate_extension


def test_extension_store_package_contains_only_valid_runtime_files(tmp_path):
    manifest = validate_extension()
    output = package_extension(output=tmp_path / "extension.zip")

    assert manifest["manifest_version"] == 3
    assert output.is_file()
    with ZipFile(output) as archive:
        assert set(archive.namelist()) == set(RUNTIME_FILES)
        packaged_manifest = json.loads(archive.read("manifest.json"))
    assert packaged_manifest["version"] == MAX_TESTED_EXTENSION_VERSION
    assert "queue_runtime.js" in archive.namelist()
    assert not any(name.startswith(("store/", "tests/")) for name in RUNTIME_FILES)


def test_packaging_and_verification_need_only_the_standard_library(tmp_path):
    """The CI job that publishes the ZIP installs nothing; ``-S`` hides the installed packages."""
    root = Path(__file__).resolve().parents[1]
    archive = tmp_path / "extension.zip"
    for command in (
        ["scripts/package_extension.py", "--output", str(archive)],
        ["scripts/verify_extension_package.py", str(archive)],
    ):
        result = subprocess.run(
            [sys.executable, "-S", *command], cwd=root, capture_output=True, text=True, timeout=60
        )
        assert result.returncode == 0, result.stderr
