"""Recompute superseded pilot/main v1 with their exact retained source snapshot."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

from common import ROOT, read, sha


def replay():
    correction = read("experiments/correction-v2.json")
    archive = ROOT / correction["source_archive"]
    if sha(correction["source_archive"]) != correction["sha256"]:
        raise ValueError("original source snapshot changed")
    with tempfile.TemporaryDirectory(prefix="ae07-original-") as temp:
        checkout = Path(temp)
        with tarfile.open(archive, "r:gz") as tar:
            members = tar.getmembers()
            if any(not m.isfile() or Path(m.name).is_absolute() or ".." in Path(m.name).parts for m in members):
                raise ValueError("invalid source snapshot member")
            tar.extractall(checkout, filter="data")
        for folder in ("data", "experiments"):
            shutil.copytree(ROOT / folder, checkout / folder)
        for stage in ("pilot", "main"):
            for folder in ("results", "reports"):
                shutil.copytree(ROOT / folder / stage, checkout / folder / stage)
        env = dict(os.environ, PYTHONPATH=str(checkout / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""), PYTHONDONTWRITEBYTECODE="1")
        for command in (["scripts/study.py", "replay", "pilot"], ["scripts/study.py", "replay", "main"],
                        ["scripts/analyze.py", "pilot", "--check"], ["scripts/analyze.py", "main", "--check"], ["scripts/analyze.py", "plan", "--check"]):
            output = subprocess.run([sys.executable, *command], cwd=checkout, env=env, capture_output=True, text=True, timeout=120)
            if output.returncode: raise ValueError({"command": command, "stderr": output.stderr})
    return {"superseded_pilot_slots": 240, "superseded_main_slots": 1280, "analysis_and_sample_plan": "exact", "temporary_snapshot_removed": True}


if __name__ == "__main__": print(replay())
