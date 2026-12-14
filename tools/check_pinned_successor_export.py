"""Replay a pinned successor with a verified parent receipt in a Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need


def verify(study, parent, freeze_pin, study_pin, runtimes):
    freeze_path = study / "freeze.json"
    need(study.parent == OWNER / "successors" and parent.is_relative_to(OWNER / "docs/results")
         and (ROOT / study).resolve() == ROOT / study and (ROOT / parent).resolve() == ROOT / parent,
         "confined successor and receipt")
    need(digest(ROOT / freeze_path) == freeze_pin, "pinned export freeze")
    freeze = json.loads((ROOT / freeze_path).read_bytes())
    parent_pin = freeze["parent_receipt_sha256"]
    need(digest(ROOT / parent) == parent_pin, "pinned export parent receipt")
    parent_files = json.loads((ROOT / parent).read_bytes())["files_sha256"]
    first = study / "results/first-attempt.json"
    run, = (study / name for name in freeze["files_sha256"] if name.startswith("run_") and name.endswith(".py"))
    tools = (Path(__file__).resolve().relative_to(ROOT), OWNER / "tools/check_adaptive_cadence_export.py")
    files = {OWNER / p: h for p, h in parent_files.items()}
    files.update({study / n: h for n, h in freeze["files_sha256"].items()})
    files.update({parent: parent_pin, freeze_path: freeze_pin, study / "results/study.json": study_pin,
                  first: digest(ROOT / first), **{p: digest(ROOT / p) for p in tools}})
    size = 0
    for path, want in files.items():
        src = ROOT / path
        need(path.is_relative_to(OWNER) and ".git" not in path.parts and src.resolve() == src and digest(src) == want,
             "confined pinned source bytes")
        size += src.stat().st_size
    need(size < 8 * 1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="ae07-pinned-successor-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(ROOT / src, path)
            need(digest(path) == expected, "stage matches source")
        need({p.name for p in stage.iterdir()} == {str(OWNER)} and not any(stage.rglob(".git")), "Gitless stage")

        def action(name):
            cmd = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(run),
                   name, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            result = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=180)
            need(result.returncode == 0, result.stderr)
            idx, field = (-3, "freeze") if name == "replay" else (-1, "study")
            cmd[idx] = "0" * 64
            rejected = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            need(rejected.returncode != 0 and "pinned " in rejected.stderr.splitlines()[-1].lower()
                 and rejected.stderr.strip().lower().endswith(f" {field}"), "incorrect pin rejected")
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
    cli.add_argument("--successor", required=True)
    cli.add_argument("--parent-receipt", type=Path, required=True)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", required=True)
    args = cli.parse_args()
    print(json.dumps(verify(OWNER / "successors" / args.successor, OWNER / args.parent_receipt,
                            args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
