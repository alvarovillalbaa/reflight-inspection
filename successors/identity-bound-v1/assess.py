"""Advisory source-bound inspection on explicit local evidence; never overwrite a result."""
import argparse
import json
from pathlib import Path
from identity_bound import inspect


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--arm", choices=("checklist", "visual", "telemetry", "multimodal", "uncertainty"), default="uncertainty")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    result = inspect(args.root, json.loads(args.case.read_text()), json.loads(args.model.read_text()), args.arm)
    if args.check:
        if result != json.loads(args.check.read_text()):
            raise ValueError("source-bound packet replay differs")
        print(json.dumps({"status": "PASS", "case_id": result["packet"]["case_id"], "physical_validation": False}))
    elif args.output:
        with args.output.open("x") as output:
            json.dump(result, output, indent=2, sort_keys=True, allow_nan=False)
            output.write("\n")
    else:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
