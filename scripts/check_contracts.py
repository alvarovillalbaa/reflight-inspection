"""Existing FND-01 validation, linked identity checks and deliberate bad inputs."""

import argparse
from copy import deepcopy
from pathlib import Path
import json
import sys
from common import ROOT, read


def check(repo):
    sys.path.insert(0, str(repo.resolve() / "src"))
    from research_contracts import validate, validate_bundle
    count = 0
    for path in sorted((ROOT / "results/contracts-v2").glob("*.json")):
        if path.name == "bundle.json": continue
        kind = "artifact" if path.name.endswith(".artifact.json") else "result" if path.name.endswith(".result.json") else path.stem
        errors = validate(json.loads(path.read_text()), kind, root=ROOT)
        if errors: raise ValueError((path.name, errors))
        count += 1
    bundle = read("results/contracts-v2/bundle.json")
    errors = validate_bundle(bundle, root=ROOT)
    if errors: raise ValueError(errors)
    artifact = read("results/contracts-v2/cases.artifact.json")
    bad = deepcopy(artifact); bad["payload_sha256"] = "0" * 64
    if not validate(bad, "artifact", root=ROOT): raise ValueError("bad hash accepted")
    bad = deepcopy(artifact); bad["payload_path"] = "../outside.json"
    if not validate(bad, "artifact", root=ROOT): raise ValueError("escaping reference accepted")
    bad = deepcopy(bundle); bad["result"]["arm_id"] = "unknown"
    if not validate_bundle(bad, root=ROOT): raise ValueError("unknown arm accepted")
    return {"envelopes": count, "linked_bundle": "PASS", "tamper_rejections": 3, "fresh_installation": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--contracts-repo", type=Path, required=True); a = p.parse_args()
    print(json.dumps(check(a.contracts_repo), indent=2))
