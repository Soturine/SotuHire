"""The API, the Companion and a CLI are separate processes over the same files."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from modules.profile.store import UniversalCareerProfileStore

ROOT = Path(__file__).resolve().parents[1]
WRITER = """
import sys
from modules.profile.models import ProfileItem
from modules.profile.service import UniversalCareerProfileService
from modules.profile.store import UniversalCareerProfileStore

service = UniversalCareerProfileService(UniversalCareerProfileStore(sys.argv[1]))
for index in range(6):
    service.add_item(ProfileItem(type="skill", title=f"{sys.argv[2]}-{index}", source="manual"))
"""


def test_two_processes_do_not_drop_each_others_facts(tmp_path: Path) -> None:
    path = tmp_path / "profiles.json"
    writers = [
        subprocess.Popen([sys.executable, "-c", WRITER, str(path), name], cwd=ROOT)
        for name in ("api", "companion", "cli")
    ]
    assert [writer.wait(timeout=60) for writer in writers] == [0, 0, 0]

    titles = {item.title for item in UniversalCareerProfileStore(path).load_active().items}
    assert titles == {
        f"{name}-{index}" for name in ("api", "companion", "cli") for index in range(6)
    }
