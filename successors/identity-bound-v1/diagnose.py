"""Retain a T2 cross-component score-shift counterexample and strict refusal."""
import argparse
import json
from pathlib import Path
import tempfile

from reflight_inspection.evidence import load_case as old_load, digest, encoded
from reflight_inspection.triage import predict
from fixtures import fixture
from identity_bound import ROOT, load_case, source_binding


def counterexample():
    model = json.loads((ROOT / "results/main-v2/model.json").read_text())
    cases = []
    with tempfile.TemporaryDirectory(prefix="ae07-identity-counterexample-") as folder:
        root = Path(folder)
        for component, configuration, temperature, vibration in (
                ("target", "v1", 310, 1), ("foreign", "v1", 490, 90), ("target", "other", 490, 90)):
            case, record = fixture(root, component=component, configuration=configuration,
                                   temperature=temperature, vibration=vibration)
            prediction = predict(old_load(root, case), model, "telemetry")
            try:
                load_case(root, case)
                admission = {"status": "admitted"}
            except ValueError as error:
                admission = {"status": "refused", "reason": str(error)}
            cases.append({"case": case, "telemetry_record": record, "case_sha256": digest(encoded(case)),
                          "legacy_prediction": prediction, "successor_admission": admission})
    return {"schema": "ae07-identity-counterexample-v1", "classification": "T2 authored data; no physical defect evidence",
            "source_sha256": source_binding(), "model_sha256": digest(encoded(model)), "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = counterexample()
    if args.check:
        assert result == json.loads(args.check.read_text())
    elif args.output:
        with args.output.open("x") as output:
            json.dump(result, output, indent=2, sort_keys=True, allow_nan=False)
            output.write("\n")
    print(json.dumps({"status": "PASS", "cases": len(result["cases"]),
                      "refused": sum(c["successor_admission"]["status"] == "refused" for c in result["cases"])}))
