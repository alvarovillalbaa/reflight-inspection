"""File-only inspection workbench. See README for case and model interfaces."""

import argparse
import json
from pathlib import Path

from .evidence import encoded, load_case
from .packet import packet, validate_packet
from .triage import ARMS, predict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--arm", choices=ARMS, default="uncertainty")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence = load_case(args.root, json.loads(args.case.read_text()))
    prediction = predict(evidence, json.loads(args.model.read_text()), args.arm)
    result = packet(evidence, prediction)
    validate_packet(result, evidence, prediction)
    args.output.write_bytes(encoded(result))
    print(result["summary"])


if __name__ == "__main__":
    main()
