"""Verify exact affine-calibration thresholds in a confined Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER / "successors/pod-affine-calibration-v1"
RECEIPT = OWNER / "docs/results/2026/12-03/pod-first-definitive-error-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(ROOT / freeze) == freeze_pin, "pinned affine calibration freeze")
    method = json.loads((ROOT / freeze).read_bytes())
    pin = method["parent_receipt_sha256"]
    need(digest(ROOT / RECEIPT) == pin, "pinned offset-only evidence")
    files = {OWNER / p:h for p,h in json.loads((ROOT / RECEIPT).read_bytes())["files_sha256"].items()}
    files.update({STUDY / n:h for n,h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    files.update({RECEIPT:pin, freeze:freeze_pin, STUDY / "results/study.json":study_pin, first:digest(ROOT / first)})
    for path in (Path(__file__).resolve(), Path(__file__).with_name("check_adaptive_cadence_export.py").resolve()):
        files[path.relative_to(ROOT)] = digest(path)
    for path, h in files.items():
        src = ROOT / path
        need(path.is_relative_to(OWNER) and ".git" not in path.parts and src.resolve() == src
             and digest(src) == h, "confined verified inputs")
    size = sum((ROOT / path).stat().st_size for path in files)
    need(size < 8*1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae07-affine-calibration-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / src, path)
            need(digest(path) == expected, "identical source bytes")
        need({p.name for p in stage.iterdir()} == {str(OWNER)} and not any(stage.rglob(".git")), "Gitless source stage")

        def verify_action(action):
            command = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(STUDY / "run_affine.py"),
                       action, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=180)
            need(got.returncode == 0, got.stderr)
            command[-3 if action == "replay" else -1] = "0"*64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned affine calibration" in bad.stderr, "incorrect pin rejected")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(independent)
    need(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "byte-identical replay and independent exact audit")
    need(not stage.exists() and all(digest(ROOT / src) == h for src,h in files.items()), "stage removed and inputs retained")
    return {"status":"PASS", "freeze_sha256":freeze_pin, "study_sha256":study_pin,
            "byte_identical_replay":True, "independent_audit":audit, "gitless":True,
            "wrong_pin_controls":{"replay":"freeze","audit":"study"}, "denial_probes_per_process":6,
            "source_files":len(files), "logical_source_bytes":size, "payload_bytes_copied":0,
            "temporary_export_removed":True, "files_sha256":{str(src.relative_to(OWNER)):h for src,h in files.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    report = verify(args.freeze_sha256, args.study_sha256, {"replay":args.replay_python,"audit":args.audit_python})
    print(json.dumps(report, sort_keys=True, indent=2))
