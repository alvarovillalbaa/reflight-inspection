"""T2 identity refusal, causal-feature invariants and packet/model provenance."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from reflight_inspection.evidence import load_case as original_load
from reflight_inspection.triage import features, predict
from fixtures import bind, fixture
import identity_bound as guarded


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ae07-identity-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.case, self.record = fixture(self.root)
        self.model = json.loads((guarded.ROOT / "results/main-v2/model.json").read_text())

    def test_foreign_component_counterexample_is_refused_before_features(self):
        self.case, self.record = fixture(self.root, component="foreign", temperature=490, vibration=90)
        old = predict(original_load(self.root, self.case), self.model, "telemetry")
        self.assertTrue(old["flagged"])
        self.assertEqual(old["features"]["telemetry"], 1)
        self.assertTrue(old["calibration_applicable"])
        with patch("identity_bound.predict", side_effect=AssertionError("foreign feature extraction")):
            with self.assertRaisesRegex(ValueError, "component_id"):
                guarded.inspect(self.root, self.case, self.model, "telemetry")

    def test_foreign_configuration_and_unknown_identity_are_refused(self):
        for field in ("component_id", "configuration"):
            for value in ("other", "", None):
                record = deepcopy(self.record); record[field] = value
                bind(self.root, self.case, record)
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    guarded.load_case(self.root, self.case)

    def test_matched_evidence_preserves_all_five_arm_predictions_and_packets(self):
        admitted = guarded.load_case(self.root, self.case)
        old = original_load(self.root, self.case)
        self.assertEqual(admitted, old)
        for arm in ("checklist", "visual", "telemetry", "multimodal", "uncertainty"):
            result = guarded.inspect(self.root, self.case, self.model, arm)
            self.assertEqual(result["packet"]["triage"], predict(old, self.model, arm))
            self.assertTrue(guarded.verify(result, self.root, self.case, self.model, arm))

    def test_missing_telemetry_remains_missing_and_requires_review(self):
        self.case["telemetry"] = None
        result = guarded.inspect(self.root, self.case, self.model)
        self.assertIn("telemetry", result["packet"]["missing_required_evidence"])
        self.assertTrue(result["packet"]["triage"]["review_required"])
        self.assertFalse(result["packet"]["evidence_complete"])

    def test_future_telemetry_and_future_history_do_not_change_features(self):
        before = features(guarded.load_case(self.root, self.case))
        self.record["samples"].append({"timestamp": "2026-01-01T00:00:01Z", "temperature": 490, "vibration": 90})
        bind(self.root, self.case, self.record)
        self.case["asset"]["service_history"] = [{"component_id": "target", "timestamp": "2026-01-02T00:00:00Z", "event": "future outcome"}]
        admitted = guarded.load_case(self.root, self.case)
        self.assertEqual(before, features(admitted))
        self.assertEqual(admitted["history"], [])

    def test_source_label_content_does_not_change_inference(self):
        before = predict(guarded.load_case(self.root, self.case), self.model, "telemetry")
        self.case["private_ground_truth"] = {"significant": True, "size_m": 999}
        self.assertEqual(before, predict(guarded.load_case(self.root, self.case), self.model, "telemetry"))

    def test_bad_hash_and_path_refused(self):
        for field, value in (("sha256", "0" * 64), ("path", "../outside.json")):
            case = deepcopy(self.case); case["telemetry"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                guarded.load_case(self.root, case)

    def test_model_case_and_packet_binding_tamper_refused(self):
        result = guarded.inspect(self.root, self.case, self.model)
        for field in ("model_sha256", "case_sha256"):
            bad = deepcopy(result);bad[field] = "0" * 64
            with self.assertRaises(ValueError):
                guarded.verify(bad, self.root, self.case, self.model)
        bad = deepcopy(result);bad["packet"]["maintenance_release"] = "approved"
        with self.assertRaises(ValueError):
            guarded.verify(bad, self.root, self.case, self.model)

    def test_target_identity_and_inputs_are_not_guessed_or_mutated(self):
        before = deepcopy((self.case, self.model))
        result = guarded.inspect(self.root, self.case, self.model)
        self.assertEqual(before, (self.case, self.model))
        self.assertEqual(result["packet"]["component_id"], "target")
        self.assertFalse(result["physical_validation"])
        self.case["asset"]["component_id"] = ""
        with self.assertRaises(ValueError):
            guarded.load_case(self.root, self.case)


if __name__ == "__main__":
    unittest.main()
