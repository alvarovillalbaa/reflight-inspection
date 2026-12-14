"""Replay and audit both frozen quorums in an isolated source stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER / "successors/pod-joint-quorum-v1"
PARENT = OWNER / "docs/results/2026/12-02/pod-mixed-omissions-verification.json"


def manifest(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    need(digest(ROOT / freeze) == freeze_pin, "pinned joint quorum freeze")
    method = json.loads((ROOT / freeze).read_bytes())
    pin = method["parent_receipt_sha256"]
    need(digest(ROOT / PARENT) == pin, "pinned mixed-omission evidence")
    files = {OWNER / name: value for name, value in json.loads((ROOT / PARENT).read_bytes())["files_sha256"].items()}
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve().relative_to(ROOT)
    files.update({PARENT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin,
                  first: digest(ROOT / first), tool: digest(ROOT / tool)})
    for path, expected in files.items():
        source = ROOT / path
        need(path.is_relative_to(OWNER) and ".git" not in path.parts and source.resolve() == source
             and digest(source) == expected, "confined pinned source")
    return files


def check(stage, action, runtime, freeze_pin, study_pin):
    entry = STUDY / "run_joint_quorum.py"
    command = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(entry), action,
               "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
    output = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=300)
    need(output.returncode == 0, output.stderr)
    if action == "audit":
        proof = json.loads(output.stdout)
        need(proof["status"] == "PASS" and proof["study_sha256"] == study_pin, "same independent study audit")
        command[-1] = "0" * 64
        control = "wrong study pin rejected"
    else:
        need(output.stdout.strip() == study_pin, "byte-identical joint-quorum replay")
        proof = None
        command[-3] = "0" * 64
        control = "wrong freeze pin rejected"
    bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=30)
    need(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect pin refused")
    print(f"Gitless joint quorum {action} passed", file=sys.stderr, flush=True)
    return proof, control


def verify(freeze_pin, study_pin, runtimes):
    files = manifest(freeze_pin, study_pin)
    size = sum((ROOT / path).stat().st_size for path in files)
    need(size <= 6*1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="ae07-joint-quorum-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, expected in files.items():
            target = stage / path
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / path, target)
            need(digest(target) == expected, "identical staged input bytes")
        need({p.name for p in stage.iterdir()} == {str(OWNER)} and not any(stage.rglob(".git")), "Gitless source owner")
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = {action: pool.submit(check, stage, action, runtime, freeze_pin, study_pin)
                     for action, runtime in runtimes.items()}
            outcomes = {action: task.result() for action, task in tasks.items()}
    need(not stage.exists() and all(digest(ROOT / path) == h for path, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": outcomes["audit"][0], "wrong_pin_controls": {action: v[1] for action, v in outcomes.items()},
            "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
            "temporary_export_removed": True, "denial_probes_per_process": 6,
            "files_sha256": {str(path.relative_to(OWNER)): h for path, h in files.items()},
            "runtimes": {action: subprocess.check_output([p, "--version"], text=True).strip()
                         for action, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
