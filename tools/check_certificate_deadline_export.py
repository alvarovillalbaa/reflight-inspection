"""Reproduce the GFRP evidence-deadline frontier in a Gitless workspace."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER / "successors/gfrp-certificate-deadline-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-feedback-latency-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(ROOT / freeze) == freeze_pin, "pinned certification method")
    method = json.loads((ROOT / freeze).read_bytes())
    pin = method["latency_receipt_sha256"]
    need(digest(ROOT / RECEIPT) == pin, "pinned latency proof")
    files = {Path(p): h for p,h in json.loads((ROOT / RECEIPT).read_bytes())["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    tool = Path(__file__).resolve()
    files.update({RECEIPT: pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin,
                  first: digest(ROOT / first), tool.relative_to(ROOT): digest(tool)})
    files.update({STUDY / n: h for n,h in method["files_sha256"].items()})
    owners = {"reflight-inspection", "propulsion-durability"}
    for path, digest_pin in files.items():
        src = ROOT / path
        need(src.is_relative_to(ROOT) and src == src.resolve() and path.parts[0] in owners
             and ".git" not in path.parts and digest(src) == digest_pin, "verified confined inputs")
    size = sum((ROOT / p).stat().st_size for p in files)
    need(size <= 4 * 1024**2, "bounded hardlinked input stage")
    independent, controls = None, {}
    with TemporaryDirectory(prefix="ae07-certificate-deadline-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, digest_pin in files.items():
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / path, dst)
            need(digest(dst) == digest_pin, "same staged source bytes")
        need({p.name for p in stage.iterdir()} == owners and not any(stage.rglob(".git")), "both Gitless source owners")
        for action,runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(STUDY / "run_deadline.py"), action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                independent = json.loads(got.stdout)
                need(independent["status"] == "PASS" and independent["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0"*64
                controls[action] = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical isolated deadline replay")
                cmd[-3] = "0"*64
                controls[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "wrong study or freeze hash unexpectedly admitted")
    need(not stage.exists() and all(digest(ROOT / p) == h for p,h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": independent, "wrong_pin_controls": controls, "source_files": len(files), "logical_bytes": size,
            "payload_bytes_copied": 0, "gitless": True, "temporary_export_removed": True, "staged_owners": sorted(owners),
            "denial_probes_per_process": 5,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k,p in runtimes.items()},
            "files_sha256": {str(src): h for src,h in files.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
