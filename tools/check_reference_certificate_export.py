"""Run the exact-reference replay and audit in a Gitless input tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER / "successors/pod-affine-reference-v1"
PARENT = OWNER / "docs/results/2026/12-03/pod-affine-shared-certificate-verification.json"
SUPPORT = OWNER / "tools/check_adaptive_cadence_export.py"


def verify(freeze_pin, study_pin, runtimes):
    freeze_path = STUDY / "freeze.json"
    need(digest(ROOT / freeze_path) == freeze_pin, "pinned reference certificate freeze")
    freeze = json.loads((ROOT / freeze_path).read_bytes())
    need(digest(ROOT / PARENT) == freeze["parent_receipt_sha256"], "pinned shared certificate receipt")
    parent_files = json.loads((ROOT / PARENT).read_bytes())["files_sha256"]
    first = STUDY / "results/first-attempt.json"
    verifier = Path(__file__).resolve().relative_to(ROOT)
    files = {OWNER / p: h for p, h in parent_files.items()}
    files.update({STUDY / n: h for n, h in freeze["files_sha256"].items()})
    files.update({PARENT: freeze["parent_receipt_sha256"], freeze_path: freeze_pin, STUDY / "results/study.json": study_pin,
                  first: digest(ROOT / first), SUPPORT: digest(ROOT / SUPPORT), verifier: digest(ROOT / verifier)})
    size = 0
    for path, want in files.items():
        src = ROOT / path
        need(path.is_relative_to(OWNER) and ".git" not in path.parts and src.resolve() == src and digest(src) == want,
             "confined pinned source bytes")
        size += src.stat().st_size
    need(size < 8 * 1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="ae07-affine-reference-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / src, path)
            need(digest(path) == expected, "stage matches source")
        need({p.name for p in stage.iterdir()} == {str(OWNER)} and not any(stage.rglob(".git")), "Gitless stage")

        def action(name):
            cmd = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(STUDY / "run_reference_certificate.py"),
                   name, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            result = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            need(result.returncode == 0, result.stderr)
            idx, field = (-3, "freeze") if name == "replay" else (-1, "study")
            cmd[idx] = "0" * 64
            rejected = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            need(rejected.returncode != 0 and f"pinned reference certificate {field}" in rejected.stderr, "incorrect pin rejected")
            return result.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, proof = pool.map(action, ("replay", "audit"))
    audit = json.loads(proof)
    need(replay == audit["study_sha256"] == study_pin and audit["status"] == "PASS", "exact replay and audit")
    need(not stage.exists() and all(digest(ROOT / src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "gitless": True, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "denial_probes_per_process": 6, "source_files": len(files), "logical_source_bytes": size, "payload_bytes_copied": 0,
            "temporary_export_removed": True, "files_sha256": {str(src.relative_to(OWNER)): h for src, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", required=True)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
