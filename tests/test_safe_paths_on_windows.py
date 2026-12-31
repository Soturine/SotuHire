"""The first save of a store is not refused because Windows spelled its path another way."""

from __future__ import annotations

import shutil
import sys
import threading
from pathlib import Path

import pytest
from modules.storage.json_recovery import atomic_write_json, json_store_lock
from modules.storage.safe_paths import UnsafeStorePath, ensure_within, resolve_within

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows path spelling")


def test_the_extended_prefix_is_the_same_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, store = tmp_path.resolve(), tmp_path.resolve() / "profiles.json"
    outside = tmp_path.resolve().parent / "outro.json"
    real = Path.resolve

    def extended(self: Path, strict: bool = False) -> Path:
        path = real(self, strict)
        return Path(f"\\\\?\\{path}") if path.suffix == ".json" else path

    monkeypatch.setattr(Path, "resolve", extended)

    assert str(ensure_within(root, store)) == str(store)
    assert str(resolve_within(root, "profiles.json")) == str(store)
    with pytest.raises(UnsafeStorePath):
        ensure_within(root, outside)


def test_parallel_first_saves_are_all_accepted(tmp_path: Path) -> None:
    failures: list[BaseException] = []

    def save(folder: Path, value: int) -> None:
        try:
            with json_store_lock(folder / "profiles.json"):
                atomic_write_json(folder / "profiles.json", {"v": value})
        except Exception as exc:  # noqa: BLE001 - every refusal is the defect
            failures.append(exc)

    for _ in range(40):
        folder = tmp_path / "profile"
        shutil.rmtree(folder, ignore_errors=True)
        threads = [threading.Thread(target=save, args=(folder, item)) for item in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

    assert failures == []
