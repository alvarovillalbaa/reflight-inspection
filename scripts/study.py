"""Frozen paired study, label-separated inference, and immutable reproduction."""

import argparse
from datetime import datetime, timezone
import gzip
import json
import subprocess
import time

from common import ROOT, bindings, check_freeze, checked, digest, encoded, read, sha, write
from reflight_inspection.evidence import load_case
from reflight_inspection.packet import packet, validate_packet
from reflight_inspection.triage import ARMS, features, fit, predict


def feature_rows(split):
    labels = {r["case_id"]: r for r in read(f"data/{split}-labels.json")}
    return [{"case_id": c["case_id"], "features": features(load_case(ROOT, c)), "significant": labels[c["case_id"]]["significant"]}
            for c in read(f"data/{split}-cases.json")]


def freeze(stage):
    target = ROOT / f"experiments/{stage}-freeze.json"
    if target.exists():
        raise ValueError("freeze is immutable; create a new study version")
    tracked = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, capture_output=True, text=True, check=True)
    if tracked.stdout:
        raise ValueError("commit source/configuration before freezing")
    files = [p.relative_to(ROOT) for folder in ("src", "scripts", "data", "experiments") for p in (ROOT / folder).rglob("*")
             if p.is_file() and p.suffix in (".py", ".json", ".pgm") and "__pycache__" not in p.parts and not p.name.endswith("-freeze.json")]
    files += [__import__("pathlib").Path("environment.json")]
    write(str(target.relative_to(ROOT)), {"study": read(f"experiments/{stage}-protocol.json")["protocol_id"], "frozen_at": datetime.now(timezone.utc).isoformat(),
          "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "bindings": bindings(files)})


def evaluate(stage):
    check_freeze(stage)
    protocol = read(f"experiments/{stage}-protocol.json")
    threshold_split, calibration_split, evaluation_split = protocol["splits"]
    model = fit(feature_rows(threshold_split), protocol, feature_rows(calibration_split))
    if stage == "main-v2" and model != read("experiments/frozen-model-v2.json"):
        raise ValueError("frozen threshold/calibration model changed")
    # Inference receives no label record. Ground truth is joined only by analysis.
    results, packets = [], []
    for case in read(f"data/{evaluation_split}-cases.json"):
        for arm in ARMS:
            try:
                evidence = load_case(ROOT, case)
                prediction = predict(evidence, model, arm)
                report = packet(evidence, prediction)
                validate_packet(report, evidence, prediction)
                results.append({"case_id": case["case_id"], "campaign_id": case["campaign_id"], "component_id": case["asset"]["component_id"],
                                "status": "valid", "prediction": prediction, "packet_sha256": digest(encoded(report))})
                packets.append(report)
            except (ValueError, KeyError, TypeError) as error:
                results.append({"case_id": case["case_id"], "campaign_id": case["campaign_id"], "component_id": case["asset"]["component_id"],
                                "arm": arm, "status": "failed", "reason": str(error)})
    return model, results, packets


def run(stage, replay=False):
    started = time.perf_counter()
    model, results, packets = evaluate(stage)
    checked(f"results/{stage}/model.json", model, replay)
    checked(f"results/{stage}/ledger.json", results, replay)
    compressed = gzip.compress(encoded(packets), mtime=0)
    path = ROOT / f"results/{stage}/packets.json.gz"
    if replay:
        if json.loads(gzip.decompress(path.read_bytes())) != packets:
            raise ValueError("packet replay changed")
    else:
        path.write_bytes(compressed)
        write(f"results/{stage}/resources.json", {"scheduled": len(results), "attempted": len(results), "unattempted": 0,
              "valid": sum(r["status"] == "valid" for r in results), "failed": sum(r["status"] != "valid" for r in results),
              "elapsed_s": time.perf_counter() - started, "provider_calls": 0, "purchased_spend_EUR": 0,
              "human_review_s": None, "energy_J": None, "timing_influences_inference": False})
    return {"stage": stage, "rows": len(results), "packets": len(packets), "replay": replay, "status": "PASS"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("command", choices=("freeze", "run", "replay")); p.add_argument("stage", choices=("main-v2",)); a = p.parse_args()
    if a.command == "freeze": freeze(a.stage)
    else: print(run(a.stage, a.command == "replay"))
