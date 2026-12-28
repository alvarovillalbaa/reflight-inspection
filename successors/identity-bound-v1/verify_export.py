"""Small gitless successor export; typed socket/DNS denial, no installations."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def verify():
    files = ["src/reflight_inspection/" + name for name in ("__init__.py", "evidence.py", "triage.py", "packet.py")]
    files += ["experiments/main-v2-freeze.json", "experiments/main-v2-protocol.json", "results/main-v2/model.json", "examples/case-v2.json"]
    case = json.loads((ROOT / "examples/case-v2.json").read_text())
    files += [case["image"]["path"], case["telemetry"]["path"]]
    files += [str(p.relative_to(ROOT)) for p in HERE.rglob("*")
              if p.is_file() and p.suffix in (".py", ".json") and "__pycache__" not in p.parts]
    files = sorted(set(files))
    copied_bytes = sum((ROOT / path).stat().st_size for path in files)
    with tempfile.TemporaryDirectory(prefix="ae07-identity-export-") as temporary:
        root = Path(temporary) / "source"
        for relative in files:
            destination = root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, destination)
        deny = root / "deny"; deny.mkdir()
        (deny / "sitecustomize.py").write_text(
            "import socket\n"
            "class DeniedSocket(socket.socket):\n"
            " def __new__(cls,*args,**kwargs): raise RuntimeError('AE07 successor network denied')\n"
            "def denied(*args,**kwargs): raise RuntimeError('AE07 successor network denied')\n"
            "socket.socket=DeniedSocket\nsocket.getaddrinfo=denied\nsocket.create_connection=denied\n")
        wrapper = ("import sys,runpy; from pathlib import Path; r=Path.cwd(); "
                   "sys.path[:0]=[str(r/'src'),str(r/'successors/identity-bound-v1'),str(r/'deny')]; "
                   "import sitecustomize; ")
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        for expression in ("import socket; socket.socket()", "import socket; socket.getaddrinfo('example.invalid',443)"):
            probe = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", wrapper + expression],
                                   cwd=root, env=environment, text=True, capture_output=True)
            if not probe.returncode or "AE07 successor network denied" not in probe.stderr:
                raise ValueError("network denial probe did not fail closed")
        commands = [
            ("unittest", ["unittest", "discover", "-s", "successors/identity-bound-v1/tests"]),
            ("diagnose", ["diagnose", "--check", "successors/identity-bound-v1/results/counterexample.json"]),
            ("assess", ["assess", "--root", ".", "--case", "examples/case-v2.json", "--model", "results/main-v2/model.json", "--check", "successors/identity-bound-v1/results/example.json"]),
        ]
        receipts = []
        for module, arguments in commands:
            code = wrapper + "sys.argv=" + repr(arguments) + ";runpy.run_module(" + repr(module) + ",run_name='__main__')"
            result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", code],
                                    cwd=root, env=environment, text=True, capture_output=True, timeout=30)
            if result.returncode:
                raise ValueError({"module": module, "stderr": result.stderr})
            receipts.append({"module": module, "exit_code": 0, "stdout": result.stdout, "stderr": result.stderr})
    return {"gitless": True, "network_and_DNS_denied": True, "fresh_installation": False,
            "files": len(files), "bytes": copied_bytes, "commands": receipts,
            "temporary_export_removed": True, "physical_validation": False}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
