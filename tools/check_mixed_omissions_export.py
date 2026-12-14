"""Reproduce the mixed-omission study from a bounded Gitless source tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER / "successors/pod-mixed-omissions-v1"
RECEIPT = OWNER / "docs/results/2026/11-28/pod-differential-bias-verification.json"
PARENT_EXPORT = "successors/pod-differential-bias-v1/results/export-manifest.json"


def read(path):
    return json.loads((ROOT / path).read_bytes())


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(ROOT / freeze) == freeze_pin, "pinned mixed-omission method")
    method = read(freeze)
    prior_pin = method["parent_receipt_sha256"]
    need(digest(ROOT / RECEIPT) == prior_pin, "pinned differential bias receipt")
    prior = read(RECEIPT)["files_sha256"]
    manifest = OWNER / PARENT_EXPORT
    need(digest(ROOT / manifest) == prior[PARENT_EXPORT], "pinned differential source export")
    files = {OWNER / p: h for p, h in read(manifest)["files_sha256"].items()}
    for path, pin in prior.items():
        name = OWNER / path
        need(name not in files or files[name] == pin, "consistent ancestor source digests")
        files[name] = pin
    first = STUDY / "results/first-attempt.json"
    files.update({RECEIPT: prior_pin, freeze: freeze_pin, STUDY / "results/study.json": study_pin,
                  first: digest(ROOT / first)})
    files.update({STUDY / n: h for n, h in method["files_sha256"].items()})
    for path in (Path(__file__).resolve(), Path(__file__).resolve().with_name("check_adaptive_cadence_export.py")):
        files[path.relative_to(ROOT)] = digest(path)
    for path, pin in files.items():
        src = ROOT / path
        need(path.is_relative_to(OWNER) and ".git" not in path.parts and src.resolve() == src
             and digest(src) == pin, "confined verified source")
    logical_bytes = sum((ROOT / p).stat().st_size for p in files)
    need(logical_bytes <= 6*1024**2, "bounded hardlinked input stage")

    with TemporaryDirectory(prefix="ae07-mixed-omissions-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, pin in files.items():
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / path, dst)
            need(digest(dst) == pin, "identical staged source bytes")
        need({p.name for p in stage.iterdir()} == {str(OWNER)} and not any(stage.rglob(".git")), "Gitless source owner")

        def verify_action(action, runtime):
            entry = str(STUDY / "run_panel_mixed_omissions.py")
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=300)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                proof = json.loads(got.stdout)
                need(proof["status"] == "PASS" and proof["study_sha256"] == study_pin, "pinned independent audit")
                cmd[-1] = "0"*64
                refusal = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical workload curves")
                proof = None
                cmd[-3] = "0"*64
                refusal = "wrong freeze pin rejected"
            denied = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(denied.returncode != 0 and "pinned" in denied.stderr, "incorrect freeze or outcome pin unexpectedly admitted")
            return action, refusal, proof

        audit, controls = None, {}
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(verify_action, action, runtime) for action, runtime in runtimes.items()]
            for task in as_completed(tasks):
                action, refusal, proof = task.result()
                controls[action] = refusal
                if proof:
                    audit = proof
                print(f"Gitless mixed omissions {action} passed", file=sys.stderr, flush=True)
    need(audit is not None and not stage.exists() and all(digest(ROOT / p) == h for p, h in files.items()),
         "removed temporary tree and preserved inputs")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "wrong_pin_controls": controls,
            "source_files": len(files), "logical_bytes": logical_bytes, "payload_bytes_copied": 0,
            "gitless": True, "temporary_export_removed": True, "denial_probes_per_process": 6,
            "files_sha256": {str(p.relative_to(OWNER)): h for p, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    proof = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(proof, sort_keys=True, indent=2))
