"""T2 authored image/telemetry evidence; no production data or services."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from reflight_inspection.evidence import append_event, digest, encoded, load_case, read_pgm, verify_events
from reflight_inspection.packet import packet, record_review, validate_packet
from reflight_inspection.triage import features, fit_threshold, predict


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ae07-unit-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        raw = b"P2\n# fixture\n8 8\n255\n" + b"180 " * 64
        (self.root / "image.pgm").write_bytes(raw)
        self.at = datetime(2026, 1, 1, tzinfo=timezone.utc)
        telemetry = {"component_id": "component-1", "configuration": "v1", "units": {"temperature": "K", "vibration": "m/s2"},
                     "samples": [{"timestamp": self.at.isoformat(), "temperature": 310, "vibration": 1}]}
        self.telemetry = telemetry
        self.case = {"schema_version": "ae07-case-v1", "case_id": "test", "inspection_time": self.at.isoformat(),
                     "procedure_ref": "urn:research-only", "ground_truth_status": "resolved",
                     "asset": {"asset_id": "uas-1", "component_id": "component-1", "configuration": "v1", "material": "aluminum-surrogate",
                               "applicability": "synthetic cover", "service_history": [], "replacement_events": []},
                     "image": {"path": "image.pgm", "sha256": digest(raw), "component_id": "component-1", "configuration": "v1",
                               "timestamp": self.at.isoformat(), "camera": "A", "lighting": "diffuse", "pose": "normal",
                               "calibration_ref": "grid", "scale_m_per_pixel": 0.001, "coverage": "declared_surface_complete", "quality_flags": []}}
        self.bind_telemetry()
        self.model = {"model_version": "ae07-transparent-v1", "thresholds": {"visual": 0.5, "telemetry": 0.5, "multimodal": 0.5},
                      "known_domains": ["A/diffuse"], "review_probability_interval": [0.3, 0.7],
                      "calibration": {a: [{"probability": 0.1 + i * 0.2} for i in range(5)] for a in ("visual", "telemetry", "multimodal")}}

    def bind_telemetry(self):
        raw = encoded(self.telemetry)
        (self.root / "telemetry.json").write_bytes(raw)
        self.case["telemetry"] = {"path": "telemetry.json", "sha256": digest(raw)}

    def evidence(self):
        return load_case(self.root, self.case)

    def report(self):
        evidence = self.evidence(); prediction = predict(evidence, self.model, "uncertainty")
        return evidence, prediction, packet(evidence, prediction)

    def test_pgm_rejects_wrong_count_and_range(self):
        for data in (b"P2 8 8 255 0", b"P2 8 8 256 " + b"0 " * 64, b"P2 8 8 255 " + b"-1 " * 64, b"P6 8 8 255"):
            with self.assertRaises(ValueError): read_pgm(data)

    def test_hash_mismatch(self):
        self.case["image"]["sha256"] = "0" * 64
        with self.assertRaises(ValueError): self.evidence()

    def test_traversal_rejected(self):
        self.case["image"]["path"] = "../outside.pgm"
        with self.assertRaises(ValueError): self.evidence()

    def test_symlink_escape_rejected(self):
        (self.root / "escape").symlink_to("/etc/hosts")
        self.case["image"]["path"] = "escape"
        with self.assertRaises(ValueError): self.evidence()

    def test_component_identity_required(self):
        self.case["asset"]["component_id"] = ""
        with self.assertRaises(ValueError): self.evidence()

    def test_image_identity_mismatch(self):
        self.case["image"]["component_id"] = "other"
        with self.assertRaises(ValueError): self.evidence()

    def test_configuration_mismatch_routes_review(self):
        self.case["image"]["configuration"] = "old"
        evidence, prediction, result = self.report()
        self.assertIn("configuration", evidence["missing"])
        self.assertTrue(prediction["review_required"])
        self.assertFalse(result["evidence_complete"])

    def test_future_telemetry_does_not_leak(self):
        before = features(self.evidence())
        self.telemetry["samples"].append({"timestamp": (self.at + timedelta(seconds=1)).isoformat(), "temperature": 490, "vibration": 90})
        self.bind_telemetry()
        self.assertEqual(before, features(self.evidence()))

    def test_stale_telemetry_is_missing(self):
        self.telemetry["samples"][0]["timestamp"] = (self.at - timedelta(seconds=60)).isoformat()
        self.bind_telemetry()
        self.assertIn("stale_telemetry", self.evidence()["missing"])

    def test_future_image_rejected(self):
        self.case["image"]["timestamp"] = (self.at + timedelta(seconds=1)).isoformat()
        with self.assertRaises(ValueError): self.evidence()

    def test_bad_units_and_nonfinite_rejected(self):
        self.telemetry["units"]["temperature"] = "C"
        self.bind_telemetry()
        with self.assertRaises(ValueError): self.evidence()
        self.telemetry["units"]["temperature"] = "K"
        self.telemetry["samples"][0]["vibration"] = -1
        self.bind_telemetry()
        with self.assertRaises(ValueError): self.evidence()

    def test_history_is_causal_and_asset_scoped(self):
        self.case["asset"]["service_history"] = [{"component_id": "component-1", "timestamp": (self.at + timedelta(days=1)).isoformat(), "event": "later outcome"}]
        self.assertEqual(self.evidence()["history"], [])
        self.case["asset"]["service_history"][0]["component_id"] = "other"
        with self.assertRaises(ValueError): self.evidence()

    def test_unknown_schema_rejected(self):
        self.case["schema_version"] = "v99"
        with self.assertRaises(ValueError): self.evidence()

    def test_unknown_domain_abstains(self):
        self.case["image"]["camera"] = "new-camera"
        _, prediction, _ = self.report()
        self.assertTrue(prediction["abstained"])
        self.assertFalse(prediction["calibration_applicable"])

    def test_incomplete_fixture_stays_incomplete(self):
        self.case["image"]["coverage"] = "partial"
        self.case["image"]["scale_m_per_pixel"] = None
        _, prediction, result = self.report()
        self.assertFalse(result["evidence_complete"])
        self.assertIn("coverage", result["missing_required_evidence"])
        self.assertIn("scale", result["missing_required_evidence"])
        self.assertEqual(result["whole_component_clearance"], "not_assessed")
        self.assertEqual(result["maintenance_release"], "not_authorized")
        self.assertEqual(prediction["route"], "review")

    def test_missing_scale_cannot_create_size(self):
        self.case["image"]["scale_m_per_pixel"] = None
        evidence = self.evidence(); prediction = predict(evidence, self.model, "visual")
        prediction["regions"] = [{"box_px": [0, 0, 4, 1], "score": 0.8}]
        result = packet(evidence, prediction)
        self.assertIsNone(result["findings"][0]["image_plane_extent_m"])

    def test_ground_truth_does_not_enter_inference(self):
        before = predict(self.evidence(), self.model, "multimodal")
        self.case["private_ground_truth"] = {"significant": True, "size_m": 100}
        self.assertEqual(before, predict(self.evidence(), self.model, "multimodal"))

    def test_unflagged_region_cannot_be_emitted_as_finding(self):
        raw = b"P2 8 8 255 " + b"20 " * 8 + b"180 " * 56
        (self.root / "image.pgm").write_bytes(raw)
        self.case["image"]["sha256"] = digest(raw)
        self.model["thresholds"]["multimodal"] = 1.0000001
        result = predict(self.evidence(), self.model, "multimodal")
        self.assertFalse(result["flagged"])
        self.assertGreater(len(result["features"]["regions"]), 0)
        self.assertEqual(result["regions"], [])

    def test_threshold_respects_false_call_budget(self):
        rows = [{"features": {"visual": score}, "significant": positive} for score, positive in ((0.1, False), (0.8, False), (0.7, True), (0.9, True))]
        self.assertGreater(fit_threshold(rows, "visual", 0), 0.8)

    def test_packet_invention_tamper_rejected(self):
        evidence, prediction, result = self.report()
        for field, value in (("maintenance_release", "approved"), ("evidence_complete", False), ("summary", "safe to fly")):
            bad = deepcopy(result); bad[field] = value
            with self.assertRaises(ValueError): validate_packet(bad, evidence, prediction)

    def test_event_tamper_and_reordering(self):
        events = []; append_event(events, "a", {"value": 1}); append_event(events, "b", {})
        with self.assertRaises(ValueError): verify_events(list(reversed(events)))
        events[0]["body"]["value"] = 2
        with self.assertRaises(ValueError): verify_events(events)

    def test_research_review_cannot_release(self):
        _, _, result = self.report()
        reviewed = record_review(result, "research-reviewer-1", "research_review_complete")
        verify_events(reviewed["events"])
        self.assertEqual(reviewed["maintenance_release"], "not_authorized")
        with self.assertRaises(ValueError): record_review(result, "reviewer", "return_to_service")
        result["maintenance_release"] = "approved"
        with self.assertRaises(ValueError): record_review(result, "reviewer", "research_review_complete")


if __name__ == "__main__": unittest.main()
