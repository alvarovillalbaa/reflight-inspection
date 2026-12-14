"""Verify the frozen adaptive acquisition study in an isolated source export."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
OWNER = Path("reflight-inspection")
STUDY = OWNER / "successors/gfrp-adaptive-cadence-v1"
RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-camera-outage-verification.json"
PARENT_EXPORT = "successors/gfrp-camera-outage-v1/results/export-manifest.json"

WRAPPER = r'''
import os, pathlib, runpy, socket, sys
original, entry, *args = sys.argv[1:]
root = pathlib.Path(original)
script = pathlib.Path(entry).resolve()
sys.path.insert(0, str(script.parent))
denied = {'os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.chmod', 'os.utime',
          'os.link', 'os.symlink', 'os.truncate', 'os.system', 'subprocess.Popen', 'os.posix_spawn', 'os.fork'}

def original_path(name):
    return isinstance(name, (bytes, str, os.PathLike)) and pathlib.Path(os.fsdecode(name)).resolve().is_relative_to(root)

def guard(event, args):
    if event.startswith('socket.') or event in denied:
        raise PermissionError(event)
    if event == 'open':
        path, _, flags = args
        if original_path(path) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise PermissionError(event)
    if event in ('os.listdir', 'os.scandir') and original_path(args[0]):
        raise PermissionError(event)

sys.addaudithook(guard)
for probe in (socket.socket, lambda: socket.getaddrinfo('example.invalid', 443),
              lambda: (root / 'README.md').read_bytes(), lambda: pathlib.Path('probe').write_bytes(b'x'),
              lambda: pathlib.Path('probe-dir').mkdir(), lambda: os.system(':')):
    try:
        probe()
    except PermissionError:
        continue
    raise RuntimeError('isolation probe allowed')
sys.argv = [str(script), *args]
runpy.run_path(str(script), run_name='__main__')
'''


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def files_to_stage(freeze_pin, study_pin):
    freeze = STUDY / "freeze.json"
    need(digest(ROOT / freeze) == freeze_pin, "pinned adaptive protocol")
    method = json.loads((ROOT / freeze).read_text())
    need(digest(ROOT / RECEIPT) == method["outage_receipt_sha256"], "pinned source receipt")
    prior = json.loads((ROOT / RECEIPT).read_text())["files_sha256"]
    ancestor = ROOT / OWNER / PARENT_EXPORT
    need(digest(ancestor) == prior[PARENT_EXPORT], "pinned blackout export")
    paths = json.loads(ancestor.read_text())["files_sha256"]
    for path, pin in prior.items():
        name = str(OWNER / path)
        need(name not in paths or paths[name] == pin, f"same captured antecedent {name}")
        paths[name] = pin
    paths[str(RECEIPT)] = method["outage_receipt_sha256"]
    paths.update({str(STUDY / n): h for n, h in method["files_sha256"].items()})
    paths[str(freeze)] = freeze_pin
    paths[str(STUDY / "results/study.json")] = study_pin
    first = STUDY / "results/first-attempt.json"
    paths[str(first)] = digest(ROOT / first)
    paths[str(Path(__file__).resolve().relative_to(ROOT))] = digest(Path(__file__))
    return paths


def verify(freeze_pin, study_pin, runtimes):
    paths = files_to_stage(freeze_pin, study_pin)
    size = 0
    with TemporaryDirectory(prefix="ae07-adaptive-cadence-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for path, pin in paths.items():
            src, dst = ROOT / path, stage / path
            need(src.resolve() == src and src.is_relative_to(ROOT) and dst.resolve().is_relative_to(stage),
                 f"safe exported path {path}")
            need(digest(src) == pin, f"unchanged source {path}")
            size += src.stat().st_size
            need(size <= 8 * 1024**2, "bounded hardlinked input stage")
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == pin, f"same staged source {path}")
        need(not any((stage / d / ".git").exists() for d in (OWNER, "propulsion-durability")), "no Git metadata")
        audit = None
        negative = {}
        for action, runtime in runtimes.items():
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str(STUDY / "run_adaptive.py"),
                   action, "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=100)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                audit = json.loads(got.stdout)
                need(audit["status"] == "PASS" and audit["study_sha256"] == study_pin, "independent pinned audit")
                cmd[-1] = "0" * 64
                negative[action] = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical policy replay")
                cmd[-3] = "0" * 64
                negative[action] = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "wrong pin unexpectedly admitted")
    need(not stage.exists() and all(digest(ROOT / p) == h for p, h in paths.items()), "cleanup and unchanged source bytes")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "wrong_pin_controls": negative,
            "source_files": len(paths), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
            "temporary_export_removed": True, "denial_probes_per_process": 6, "files_sha256": paths,
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
