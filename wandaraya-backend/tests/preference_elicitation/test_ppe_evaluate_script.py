from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = BACKEND_ROOT / "scripts" / "ppe_evaluate.py"
FIXTURES_PATH = (
    BACKEND_ROOT / "tests" / "preference_elicitation" / "fixtures" / "evaluation_fixtures.json"
)


def test_ppe_evaluate_script_runs_offline_and_exits_zero() -> None:
    env = dict(os.environ)
    env.pop("GEMINI_API_KEY", None)
    env["PYTHONIOENCODING"] = "utf-8"

    completed = subprocess.run(
        [sys.executable, str(SCRIPT_PATH)],
        cwd=str(BACKEND_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert FIXTURES_PATH.is_file(), FIXTURES_PATH
    assert "DEVELOPMENT ONLY - NOT EVIDENCE" in completed.stdout
    assert "Rule extractor precision/recall" in completed.stdout
    assert "Scripted LLM guard drops by reason" in completed.stdout
    assert "Scripted-answer session simulation" in completed.stdout
    assert "Mapper PPEAdapter acceptance" in completed.stdout
    assert "Adaptive phrasing counters" in completed.stdout
    assert "--live is OFF by default and was not used." in completed.stdout
