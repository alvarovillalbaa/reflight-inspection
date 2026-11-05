"""Deterministic examples, detector/evidence cards and deidentified error handoff."""

import argparse
from common import checked, read
from reflight_inspection.evidence import load_case
from reflight_inspection.packet import packet
from reflight_inspection.triage import predict
from common import ROOT


def build():
    cases = read("data/test-cases.json")
    case = cases[6]  # deliberately occluded/incomplete, retained in the public interface example
    model = read("results/main-v2/model.json")
    evidence = load_case(ROOT, case)
    report = packet(evidence, predict(evidence, model, "uncertainty"))
    labels = {r["case_id"]: r for r in read("data/test-labels.json")}
    errors = []
    counts = {}
    for row in read("results/main-v2/ledger.json"):
        if row["status"] != "valid":
            key = "invalid"
        elif labels[row["case_id"]]["significant"] and not row["prediction"]["flagged"]:
            key = "missed_significant"
        elif not labels[row["case_id"]]["significant"] and row["prediction"]["flagged"]:
            key = "false_component_call"
        elif row["prediction"]["out_of_domain"]:
            key = "domain_shift"
        else:
            continue
        arm = row.get("prediction", {}).get("arm", row.get("arm"))
        group = key + ":" + arm
        counts[group] = counts.get(group, 0) + 1
        if counts[group] <= 2:
            errors.append({"case_id": row["case_id"], "arm": arm, "error_type": key,
                           "label": labels[row["case_id"]], "prediction": row.get("prediction"), "synthetic_only": True})
    card = {"schema_version": "ae07-detector-card-v1", "model_version": model["model_version"], "inference_version": "ae07-triage-v2",
            "intended_use": "offline inspection-evidence triage research on authored visible motor-cover surrogate indications",
            "input": "8-bit grayscale P2 PGM plus component-bound timestamped K/m/s2 telemetry and causal history",
            "taxonomy": ["synthetic visible linear surface indication"], "significant_definition": "generator indication extent >=0.004 m; not a physical significance threshold",
            "training": "no learned image weights; authored features; separate threshold and probability-calibration campaigns",
            "thresholds": model["thresholds"], "calibration": model["calibration"], "known_domains": model["known_domains"],
            "domain_shift_policy": "uncertainty comparator abstains; calibration_applicable false; other arms report flags diagnostically",
            "limitations": ["no real defects, qualified assessor, POD/a90/95 or maintenance authority", "telemetry correlation is authored and no localized defect evidence",
                            "PGM only; no pretrained models, downloaded images or empirical training", "workload is a fraction/field-count estimate, no measured human saving"],
            "evidence_card": "data_cards/synthetic-v2.json", "results": "reports/main-v2/analysis.json"}
    data_card = {"schema_version": "ae07-data-card-v1", "evidence_class": "synthetic_fixture", "origin": "authored scripts/fixtures.py",
                 "rights": {"basis": "authored private research", "allowed_uses": ["private research", "reproduction"], "redistribution": "requires_review"},
                 "sensitivity": "synthetic_only", "ground_truth": "generator geometry and declared SI scale; not physical inspection; automated assessor fixture-generator-v1",
                 "units": {"size": "m", "temperature": "K", "vibration": "m/s2"},
                 "splits": {s: len(read(f"data/{s}-cases.json")) for s in ("pilot", "threshold", "calibration", "test")},
                 "grouping": "specimen, aircraft and campaign disjoint across splits; repeat visits and augmentation descendants nested",
                 "retention": "versioned fixture lineage retained with release; no real people/assets; no external observations redistributed",
                 "deletion": "any future rights withdrawal requires a new dataset version and derived artifact invalidation; no revocable private observations in this fixture",
                 "limitations": card["limitations"]}
    return {"examples/case-v2.json": case, "examples/packet-v2.json": report, "reports/main-v2/counterexamples.json": {"counts": counts, "examples": errors},
            "model_cards/detector-v2.json": card, "data_cards/synthetic-v2.json": data_card}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--check", action="store_true"); a = p.parse_args()
    for path, obj in build().items(): checked(path, obj, a.check)
    print("examples/cards/counterexamples reproduced")
