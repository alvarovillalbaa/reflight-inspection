"""T2 flat cover and authored telemetry; no material specimens or measured labels."""
from reflight_inspection.evidence import digest, encoded


def fixture(root, *, component="target", configuration="v1", temperature=310, vibration=1):
    raw = b"P2 8 8 255 " + b"180 " * 64
    (root / "image.pgm").write_bytes(raw)
    case = {"schema_version": "ae07-case-v1", "case_id": "T2-target",
            "inspection_time": "2026-01-01T00:00:00Z", "procedure_ref": "urn:T2:research-only",
            "ground_truth_status": "resolved",
            "asset": {"asset_id": "T2-aircraft", "component_id": "target", "configuration": "v1",
                      "material": "aluminum-surrogate", "applicability": "T2-flat-cover",
                      "service_history": [], "replacement_events": []},
            "image": {"path": "image.pgm", "sha256": digest(raw), "component_id": "target",
                      "configuration": "v1", "timestamp": "2026-01-01T00:00:00Z", "camera": "camera-A",
                      "lighting": "diffuse", "pose": "normal", "calibration_ref": "T2-grid",
                      "scale_m_per_pixel": .001, "coverage": "declared_surface_complete", "quality_flags": []}}
    record = {"component_id": component, "configuration": configuration,
              "units": {"temperature": "K", "vibration": "m/s2"},
              "samples": [{"timestamp": "2026-01-01T00:00:00Z", "temperature": temperature, "vibration": vibration}]}
    bind(root, case, record)
    return case, record


def bind(root, case, record):
    raw = encoded(record)
    (root / "telemetry.json").write_bytes(raw)
    case["telemetry"] = {"path": "telemetry.json", "sha256": digest(raw)}
