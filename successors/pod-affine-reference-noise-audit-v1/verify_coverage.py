"""Audit the frozen reference-noise result after checking protocol coverage."""

import argparse
import json
from pathlib import Path
import sys


def require_coverage(plan, recorded):
    expected = {
        f"{budget}/{gain}"
        for budget in plan["affected_channel_budgets"]
        for gain in plan["gain_halfwidth_ppm"]
    }
    checkpoints = recorded.get("checkpoints")
    if not isinstance(checkpoints, dict) or set(checkpoints) != expected:
        raise ValueError("reference-noise result must have the exact set of registered checkpoints")

    references = {str(reference) for reference in plan["fixed_reference_signal_units"]}
    for key, checkpoint in checkpoints.items():
        fixed = checkpoint.get("fixed") if isinstance(checkpoint, dict) else None
        if not isinstance(fixed, dict) or set(fixed) != references:
            raise ValueError(f"checkpoint {key} must contain every registered fixed reference")
        if not isinstance(checkpoint.get("optimum"), dict):
            raise ValueError(f"checkpoint {key} must contain an optimum")
    return len(checkpoints), len(references)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate reference-noise result field: {key}")
        result[key] = value
    return result


def verify_archive(freeze_sha256, study_sha256):
    archive = Path(__file__).resolve().parents[1] / "pod-affine-reference-noise-v1"
    sys.path.insert(0, str(archive))
    from audit_reference_noise import verify
    from run_reference_noise import FREEZE, STUDY, bind, digest, load

    if digest(FREEZE) != freeze_sha256 or digest(STUDY) != study_sha256:
        raise ValueError("reference-noise input differs from its pin")
    plan, panel, earlier, offset, scale, freeze = bind()
    if load(FREEZE) != freeze:
        raise ValueError("reference-noise source differs from its freeze")
    recorded = json.loads(STUDY.read_bytes(), object_pairs_hook=unique_fields)
    checkpoints, references = require_coverage(plan, recorded)
    marker = {
        "study": freeze["study"], "parent_study_sha256": freeze["parent_study_sha256"],
        "freeze_sha256": freeze_sha256,
    }
    if any(recorded.get(name) != value for name, value in marker.items()):
        raise ValueError("reference-noise result does not match the frozen study")
    result = verify(plan, panel, earlier, offset, scale, marker, recorded)
    if result["literal_counterexamples"] != checkpoints * (references + 1):
        raise ValueError("reference-noise audit did not verify every registered witness")
    return result | {"registered_checkpoints": checkpoints, "fixed_references_per_checkpoint": references,
                     "study_sha256": study_sha256}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    arguments = parser.parse_args()
    print(json.dumps(verify_archive(arguments.freeze_sha256, arguments.study_sha256), sort_keys=True))
