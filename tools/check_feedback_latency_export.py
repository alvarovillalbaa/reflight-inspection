"""Verify delayed GFRP acquisition in a bounded two-repository export."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER / "successors/gfrp-feedback-latency-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-adaptive-cadence-verification.json"


def files_to_stage(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    need(digest(ROOT / freeze) == freeze_pin, "pinned feedback latency freeze")
    method = json.loads((ROOT / freeze).read_text())
    need(digest(ROOT / RECEIPT) == method["adaptive_receipt_sha256"], "pinned adaptive receipt")
    paths = {Path(p): h for p, h in json.loads((ROOT / RECEIPT).read_text())["files_sha256"].items()}
    first = STUDY / "results/first-attempt.json"
    paths.update({RECEIPT: method["adaptive_receipt_sha256"], freeze: freeze_pin,
                  STUDY / "results/study.json": study_pin, first: digest(ROOT / first)})
    paths.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    tool = Path(__file__).resolve()
    paths[tool.relative_to(ROOT)] = digest(tool)
    return paths


def verify(freeze_pin, study_pin, runtimes):
    files = files_to_stage(freeze_pin, study_pin)
    size = sum((ROOT / p).stat().st_size for p in files)
    need(size <= 8 * 1024**2, "bounded hardlinked input stage")
    owners = {"reflight-inspection", "propulsion-durability"}
    with TemporaryDirectory(prefix="ae07-feedback-latency-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, pin in files.items():
            src, dst = ROOT / path, stage / path
            need(src.resolve() == src and path.parts[0] in owners and ".git" not in path.parts
                 and src.is_relative_to(ROOT) and digest(src) == pin, "verified confined input")
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == pin, "same staged source bytes")
        need({p.name for p in stage.iterdir()} == owners and all(not (stage / r / ".git").exists() for r in owners),
             "both Gitless source owners")
        audit, negatives = None, {}
        entry = str(STUDY / "run_latency.py")
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                need(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0" * 64
                negatives[action] = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical latency replay")
                cmd[-3] = "0" * 64
                negatives[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "wrong hash unexpectedly admitted")
            print(f"Gitless feedback latency {action} passed", file=sys.stderr, flush=True)
    need(not Path(tmp).exists() and all(digest(ROOT / p) == h for p, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "wrong_pin_controls": negatives, "source_files": len(files), "logical_bytes": size,
            "payload_bytes_copied": 0, "gitless": True, "temporary_export_removed": True, "staged_owners": sorted(owners),
            "denial_probes_per_process": 5,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
            "files_sha256": {str(src): h for src, h in files.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
