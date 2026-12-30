"""A page pasted as text may bring thousands of spaces or dashes in a row.

CodeQL found it in the pull request of 2.2.0: with one thousand spaces inside a requirement the
reading never finished, because the pattern that finds "(desejável)" cost the cube of the run.
Now a run of 20,000 takes seconds with the whole start of Python included.
"""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
READ_AND_MATCH = """
import sys
from modules.ai.structured_job_extractor import extract_structured_job_local
from modules.ai.structured_resume_extractor import extract_structured_resume_local
from modules.matching.engine import analyze_match_v2
from modules.parsers.job_requirements import stated_requirements

run = sys.argv[1] * 20_000
ad = (
    f"Vaga{run}boa\\nRequisitos:\\n- Python{run}(desejavel)\\n- SQL{run}avancado\\n"
    f"- Ingles{run}nao e necessario{run}x\\nPagamos R$ 5{run}0. Docker{run}sera diferencial"
)
resume = (
    f"Ana Souza\\nEXPERIENCIA\\nAnalista{run}x\\nEmpresa{run}2020 - 2021\\n"
    f"HABILIDADES\\nPython{run}Docker\\nSQL"
)
assert stated_requirements(ad)
analyze_match_v2(
    resume=extract_structured_resume_local(resume).output,
    job=extract_structured_job_local(ad).output,
    resume_text=resume,
)
"""


@pytest.mark.parametrize("character", [" ", "\t", "\u00a0", "-", "(", ",", "."])
def test_long_runs_of_one_character_are_read_in_reasonable_time(character):
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", READ_AND_MATCH, character],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
