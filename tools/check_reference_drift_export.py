"""Verify exact reference drift thresholds on staged, network-denied inputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_adaptive_cadence_export import OWNER, ROOT, WRAPPER, digest, need

STUDY = OWNER / "successors/pod-affine-reference-drift-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze, result = STUDY / "freeze.json", STUDY / "results/study.json"
    need(digest(ROOT / freeze) == freeze_pin and digest(ROOT / result) == study_pin, "pinned reference drift inputs")
    method = json.loads((ROOT / freeze).read_bytes())
    paths = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    for path in (Path(__file__).resolve().relative_to(ROOT), result.with_name("first-attempt.json")):
        paths[path] = digest(ROOT / path)
    paths.update({freeze: freeze_pin, result: study_pin})
    size = sum((ROOT / path).stat().st_size for path in paths)
    need(size < 8 * 1024**2, "bounded hardlinked input stage")
    entry = str(STUDY / "run_drift.py")
    with TemporaryDirectory(prefix="ae07-reference-drift-proof-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, pin in paths.items():
            src = ROOT / path
            need(src.resolve() == src and path.is_relative_to(OWNER) and ".git" not in path.parts
                 and digest(src) == pin, "confined verified input")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == pin, "same staged input bytes")
        need({p.name for p in stage.iterdir()} == {str(OWNER)} and not any(stage.rglob(".git")), "Gitless source stage")

        def action(name, freeze_arg=freeze_pin, study_arg=study_pin):
            cmd = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, name,
                   "--freeze-sha256", freeze_arg, "--study-sha256", study_arg]
            return subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=420)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, raw = pool.map(action, ("replay", "audit"))
        need(replay.returncode == raw.returncode == 0, replay.stderr + raw.stderr)
        audit = json.loads(raw.stdout)
        need(replay.stdout.strip() == audit["study_sha256"] == study_pin and audit["status"] == "PASS",
             "byte-identical drift replay and independent proof")
        wrong_method = action("replay", freeze_arg="0"*64)
        wrong_study = action("audit", study_arg="0"*64)
        need(wrong_method.returncode != 0 and "pinned reference drift method" in wrong_method.stderr
             and wrong_study.returncode != 0 and "pinned reference drift outcome" in wrong_study.stderr,
             "incorrect method and study pins refused")

        staged = stage / result
        edited = json.loads(staged.read_bytes())
        edited["checkpoints"]["2/0/0"]["fixed"]["0"]["channels"][0]["true_drift"] = "1"
        staged.unlink()
        staged.write_text(json.dumps(edited), encoding="utf-8")
        bad = action("audit", study_arg=digest(staged))
        need(bad.returncode != 0 and "each explanation obeys the calibration and drift limits" in bad.stderr,
             "invalid recalibrated witness refused even with a matching digest")
    need(not stage.exists() and all(digest(ROOT / path) == pin for path, pin in paths.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "gitless": True, "source_files": len(paths),
            "logical_source_bytes": size, "payload_bytes_copied": 0, "temporary_export_removed": True,
            "denial_probes_per_process": 6, "negative_controls": {"wrong_pins": 2, "rehashed_invalid_drift": 1},
            "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in paths.items()},
            "runtimes": {name: subprocess.check_output([p, "--version"], text=True).strip()
                         for name, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
