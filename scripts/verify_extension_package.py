"""Verify the packaged extension has the exact safe runtime payload."""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

try:
    from scripts.package_extension import DIST_DIR, RUNTIME_FILES, validate_extension
except ModuleNotFoundError:  # execução direta: python scripts/verify_extension_package.py
    from package_extension import DIST_DIR, RUNTIME_FILES, validate_extension

COMPATIBILITY = Path(__file__).resolve().parents[1] / "modules/local_api/compatibility.py"


def _tested_extension_version() -> str:
    """Read the constant without importing its package, which needs the installed app."""
    for node in ast.parse(COMPATIBILITY.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "MAX_TESTED_EXTENSION_VERSION"
            for target in node.targets
        ):
            return str(ast.literal_eval(node.value))
    raise ValueError("MAX_TESTED_EXTENSION_VERSION não encontrado em compatibility.py.")


MAX_TESTED_EXTENSION_VERSION = _tested_extension_version()


def verify_package(path: Path) -> dict[str, object]:
    expected_manifest = validate_extension()
    expected_names = set(RUNTIME_FILES)
    try:
        with ZipFile(path) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)):
                raise ValueError("ZIP contém entradas duplicadas.")
            if set(names) != expected_names:
                missing = sorted(expected_names - set(names))
                unexpected = sorted(set(names) - expected_names)
                raise ValueError(f"Payload divergente; ausentes={missing}; extras={unexpected}")
            for name in names:
                pure = PurePosixPath(name)
                if pure.is_absolute() or ".." in pure.parts or "\\" in name:
                    raise ValueError(f"Entrada insegura no ZIP: {name}")
            packaged_manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
    except BadZipFile as exc:
        raise ValueError("Artefato não é um ZIP válido.") from exc
    if packaged_manifest != expected_manifest:
        raise ValueError("Manifest empacotado diverge do manifest validado.")
    if packaged_manifest.get("version") != MAX_TESTED_EXTENSION_VERSION:
        raise ValueError(f"O Companion foi testado com a extensão {MAX_TESTED_EXTENSION_VERSION}.")
    return packaged_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path",
        type=Path,
        nargs="?",
        default=DIST_DIR / f"sotuhire-extension-v{MAX_TESTED_EXTENSION_VERSION}.zip",
    )
    args = parser.parse_args()
    manifest = verify_package(args.path)
    print(f"Pacote da extensão v{manifest['version']} verificado: {args.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
