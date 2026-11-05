"""Bounded gitless, network-denied replay of the actual source and fixtures."""

from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from common import ROOT, write


def verify():
    commands = [["-m", "unittest", "discover", "-s", "tests/unit"],
                ["scripts/study.py", "replay", "pilot"], ["scripts/study.py", "replay", "main"],
                ["scripts/analyze.py", "pilot", "--check"], ["scripts/analyze.py", "main", "--check"],
                ["scripts/analyze.py", "plan", "--check"], ["scripts/deliver.py", "--check"],
                ["scripts/export.py", "--check"], ["scripts/verify.py"],
                ["scripts/splits.py", "pilot", "threshold", "calibration", "test"],
                ["-m", "reflight_inspection", "--root", ".", "--case", "examples/case.json", "--model", "results/main/model.json", "--output", "cli-packet.json"]]
    with tempfile.TemporaryDirectory(prefix="ae07-source-") as temp:
        checkout = Path(temp) / "source"; checkout.mkdir()
        for folder in ("src", "scripts", "tests", "experiments", "data", "results", "reports", "examples", "model_cards", "data_cards"):
            shutil.copytree(ROOT / folder, checkout / folder, ignore=shutil.ignore_patterns("__pycache__", "tmp"))
        shutil.copytree(ROOT / "docs/sources", checkout / "docs/sources")
        shutil.copytree(ROOT / "docs/models", checkout / "docs/models")
        shutil.copy2(ROOT / "environment.json", checkout / "environment.json")
        deny = Path(temp) / "deny"; deny.mkdir()
        (deny / "sitecustomize.py").write_text("import socket\nclass DisabledSocket(socket.socket):\n    def __new__(cls,*a,**k):\n        raise RuntimeError('AE-07 network denied')\nsocket.socket=DisabledSocket\n")
        env = dict(os.environ, PYTHONPATH=str(checkout / "src") + os.pathsep + str(deny), PYTHONDONTWRITEBYTECODE="1")
        probe = subprocess.run([sys.executable, "-c", "import socket; socket.socket()"], cwd=checkout, env=env, capture_output=True, text=True)
        if probe.returncode == 0 or "AE-07 network denied" not in probe.stderr: raise ValueError("network probe did not fail closed")
        receipts = []
        for command in commands:
            output = subprocess.run([sys.executable, *command], cwd=checkout, env=env, capture_output=True, text=True, timeout=120)
            receipt = {"command": [Path(sys.executable).name, *command], "exit_code": output.returncode, "stdout": output.stdout, "stderr": output.stderr}
            receipts.append(receipt)
            if output.returncode: raise ValueError(receipt)
        if (checkout / "cli-packet.json").read_bytes() != (checkout / "examples/packet.json").read_bytes(): raise ValueError("CLI packet differs")
    return {"verified_at": datetime.now(timezone.utc).isoformat(), "gitless": True, "network_denial_probe": "PASS", "commands": receipts,
            "fresh_installation": False, "external_schema_validator_in_export": False, "temporary_resources_removed": True}


if __name__ == "__main__":
    write("docs/results/2026/11-05/source-export.json", verify())
    print("gitless network-denied source replay PASS")
