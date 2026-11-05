"""Repository-local I/O; no installation or sibling mutation."""

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from reflight_inspection.evidence import digest, encoded


def read(path):
    return json.loads((ROOT / path).read_text())


def write(path, value):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded(value))


def sha(path):
    return digest((ROOT / path).read_bytes())


def checked(path, value, check=False):
    if check:
        if (ROOT / path).read_bytes() != encoded(value):
            raise ValueError("reproduction mismatch: " + str(path))
    else:
        write(path, value)


def bindings(paths):
    return {str(p): sha(p) for p in sorted(paths)}


def check_freeze(stage):
    freeze = read(f"experiments/{stage}-freeze.json")
    for path, expected in freeze["bindings"].items():
        if sha(path) != expected:
            raise ValueError("frozen input changed: " + path)
    return freeze
