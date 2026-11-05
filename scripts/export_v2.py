"""Authoritative v2 FND-01 export; correct the superseded exporter path."""

import argparse
from common import ROOT, check_freeze, checked, digest, encoded, read, sha
from reflight_inspection.triage import ARMS

LIMITS = ["Authored synthetic inspection evidence; no physical probability of detection or a90/95",
          "Review units/fractions are workflow estimates, not human time savings",
          "No maintenance release, airworthiness, hidden-defect or whole-component clearance authority"]


def build():
    freeze = check_freeze("main-v2")
    protocol = read("experiments/main-v2-protocol.json")
    analysis = read("reports/main-v2/analysis.json")
    cases = read("data/test-cases.json")
    docs = {}
    def ref(name, path, scope="payload"):
        h = digest(encoded(docs[path])) if path in docs else sha(path)
        return {"artifact_id": "ae07-" + name, "locator": path, "sha256": h, "hash_scope": scope}
    paths = {"cases": "data/test-cases.json", "labels": "data/test-labels.json", "model": "results/main-v2/model.json",
             "ledger": "results/main-v2/ledger.json", "analysis": "reports/main-v2/analysis.json", "figure": "reports/main-v2/sensitivity.svg",
             "counterexamples": "reports/main-v2/counterexamples.json", "packet": "examples/packet-v2.json", "detector-card": "model_cards/detector-v2.json"}
    for name, path in paths.items():
        docs[f"results/contracts-v2/{name}.artifact.json"] = {"schema_version": "0.1.0", "artifact_id": "ae07-" + name, "project_id": "AE-07",
            "artifact_type": "inspection-" + name, "producer_version": "0.1.1", "payload_path": path, "payload_sha256": sha(path),
            "payload_schema": "urn:ae07:" + name + ":v1", "evidence_class": "synthetic_fixture",
            "units": {"time": "s", "temperature": "K", "vibration": "m/s2", "size": "m", "image": "pixel"},
            "provenance": {"source_refs": ["docs/sources/AE-07-reflight-inspection.md", "docs/models/decisions/data-acquisition.md"],
                           "created_at": freeze["frozen_at"], "producer_revision": freeze["code_revision"], "parent_artifact_ids": []}, "limitations": LIMITS}
    dataset = {"schema_version": "0.1.0", "dataset_id": "ae07-evidence-v1", "project_id": "AE-07", "payload": ref("cases", paths["cases"]),
        "source_url": "urn:ae07:authored:inspection-fixtures:v1", "source_version": "1", "accessed_on": "2026-11-05", "evidence_class": "synthetic_fixture",
        "rights": {"status": "permission_confirmed", "basis": "Authored fixtures; private research and reproduction authorized", "allowed_uses": ["private research", "offline reproduction"], "redistribution": "requires_review"},
        "sensitivity": "synthetic_only", "row_count": len(cases), "splits": [{"name": "evaluation", "record_ids": [c["case_id"] for c in cases]}],
        "split_policy": {"grouping_key": "aircraft/component and acquisition campaign; descendants inherit grouping", "time_policy": "latest observations at or before inspection; future maintenance outcomes unavailable",
                         "deduplication_policy": "raw SHA-256 and brightness-invariant MAE; disjoint pilot, threshold, calibration and test campaigns",
                         "holdout_access_policy": "thresholds and calibration frozen before test inference; labels joined only by analysis"}, "parent_dataset_ids": [], "limitations": LIMITS}
    docs["results/contracts-v2/dataset.json"] = dataset
    experiment = {"schema_version": "0.1.0", "experiment_id": "ae07-main-v2", "project_id": "AE-07", "study_stage": "fixture",
        "protocol_id": protocol["protocol_id"], "protocol_sha256": sha("experiments/main-v2-protocol.json"), "code_revision": freeze["code_revision"],
        "dependency_lock_sha256": sha("environment.json"), "input_artifacts": [ref("cases", paths["cases"]), ref("labels", paths["labels"])],
        "input_manifests": [ref("dataset-manifest", "results/contracts-v2/dataset.json", "manifest")],
        "arms": [{"arm_id": arm, "kind": "classical", "configuration_ref": "experiments/main-v2-protocol.json", "configuration_sha256": sha("experiments/main-v2-protocol.json"),
                  "budget": {"max_model_calls": 0, "max_tool_calls": 0, "max_input_tokens": 0, "max_output_tokens": 0, "max_wall_time_ms": 120000, "max_spend": {"amount": 0, "currency": "EUR"}}} for arm in ARMS],
        "scenario_ids": [c["case_id"] for c in cases], "seed_policy": "frozen authored per-campaign Random seeds; shared evidence across arms", "repetitions_per_scenario": 1,
        "independent_unit": "synthetic acquisition campaign", "split_policy": protocol["split_policy"],
        "metrics": [{"metric_id": "component-sensitivity", "definition": "flagged significant inspections / all significant inspections; failures are misses", "unit": "1", "direction": "maximize", "denominator": "all scheduled significant inspections", "aggregation": "ratio of campaign sums; campaign bootstrap"}],
        "primary_metric_id": "component-sensitivity", "failure_policy": protocol["failure_policy"], "analysis_plan": protocol["analysis"], "stopping_rule": protocol["stopping"], "limitations": LIMITS}
    docs["results/contracts-v2/experiment.json"] = experiment
    n = len(cases)
    for arm in ARMS:
        metric = analysis["arms"][arm]["component_sensitivity"]
        failed = analysis["arms"][arm]["failed"]
        docs[f"results/contracts-v2/{arm}.result.json"] = {"schema_version": "0.1.0", "result_id": "ae07-" + arm, "project_id": "AE-07", "experiment_id": "ae07-main-v2",
            "arm_id": arm, "metric_id": "component-sensitivity", "evidence_class": "synthetic_fixture", "scheduled_count": n, "attempted_count": n,
            "unattempted_count": 0, "unattempted_reasons": [], "valid_count": n - failed, "failed_count": failed, "independent_unit_count": metric["campaigns"],
            "estimate": {"status": "reported", "value": metric["value"], "unit": "1", "method": "scheduled significant-inspection sensitivity; campaign clustered uncertainty in linked analysis"},
            "failures": [{"type": "invalid_row", "count": failed}] if failed else [], "analysis_artifact": ref("analysis", paths["analysis"]), "limitations": LIMITS}
    docs["results/contracts-v2/bundle.json"] = {"dataset": dataset, "experiment": experiment, "result": docs["results/contracts-v2/uncertainty.result.json"],
        "bindings": {"protocol": {"locator": "experiments/main-v2-protocol.json", "sha256": sha("experiments/main-v2-protocol.json")},
                     "dependency_lock": {"locator": "environment.json", "sha256": sha("environment.json")}}}
    return docs


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--check", action="store_true"); a = p.parse_args()
    for path, obj in build().items(): checked(path, obj, a.check)
    print("FND-01 envelopes reproduced")
