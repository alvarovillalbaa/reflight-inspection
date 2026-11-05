"""Bounded file ingestion and append-only, hash-linked inspection evidence."""

from datetime import datetime
import hashlib
import json
import math
from pathlib import Path


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def resolve(root, relative):
    path = Path(relative)
    root = Path(root).resolve()
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("relative confined evidence path required")
    target = (root / path).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError("missing or escaping evidence")
    return target


def timestamp(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timezone required")
    return result


def finite(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError("invalid numerical evidence")
    return value


def read_pgm(data):
    """Read bounded ASCII PGM P2, including comments; never invoke a codec."""
    if len(data) > 2_000_000:
        raise ValueError("image too large")
    tokens = b" ".join(line.split(b"#", 1)[0] for line in data.splitlines()).split()
    if len(tokens) < 4 or tokens[0] != b"P2":
        raise ValueError("only P2 grayscale PGM is supported")
    width, height, maximum = map(int, tokens[1:4])
    if not (8 <= width <= 256 and 8 <= height <= 256 and maximum == 255):
        raise ValueError("image dimensions/range outside supported domain")
    pixels = [int(v) for v in tokens[4:]]
    if len(pixels) != width * height or any(not 0 <= p <= 255 for p in pixels):
        raise ValueError("invalid PGM samples")
    return width, height, pixels


def load_case(root, case):
    """Validate observations only. Ground truth is never an ingestion input."""
    if case.get("schema_version") != "ae07-case-v1":
        raise ValueError("unknown case schema")
    asset = case["asset"]
    for key in ("asset_id", "component_id", "configuration", "material", "applicability", "service_history", "replacement_events"):
        if key not in asset or asset[key] is None:
            raise ValueError("missing asset identity/history")
    if any(not asset[k] for k in ("asset_id", "component_id", "configuration", "material", "applicability")):
        raise ValueError("empty asset identity")
    at = timestamp(case["inspection_time"])
    missing = []
    image = case.get("image")
    pixels = None
    if image is None:
        missing.append("image")
    else:
        raw = resolve(root, image["path"]).read_bytes()
        if digest(raw) != image["sha256"]:
            raise ValueError("image digest mismatch")
        pixels = read_pgm(raw)
        if timestamp(image["timestamp"]) > at:
            raise ValueError("future image")
        if (at - timestamp(image["timestamp"])).total_seconds() > 3600:
            missing.append("stale_image")
        if image.get("component_id") != asset["component_id"]:
            raise ValueError("image component mismatch")
        if image.get("configuration") != asset["configuration"]:
            missing.append("configuration")
        for key in ("camera", "lighting", "pose", "calibration_ref"):
            if not image.get(key):
                missing.append(key)
        scale = image.get("scale_m_per_pixel")
        if scale is None:
            missing.append("scale")
        else:
            finite(scale, 1e-7, 1)
        if image.get("coverage") != "declared_surface_complete":
            missing.append("coverage")
        if image.get("quality_flags"):
            missing.append("image_quality")
    telemetry = case.get("telemetry")
    samples = []
    if telemetry is None:
        missing.append("telemetry")
    else:
        raw = resolve(root, telemetry["path"]).read_bytes()
        if digest(raw) != telemetry["sha256"]:
            raise ValueError("telemetry digest mismatch")
        record = json.loads(raw)
        if record.get("units") != {"temperature": "K", "vibration": "m/s2"}:
            raise ValueError("telemetry units required")
        if record.get("component_id") != asset["component_id"] or record.get("configuration") != asset["configuration"]:
            missing.append("telemetry_configuration")
        for sample in record["samples"]:
            finite(sample["temperature"], 200, 500)
            finite(sample["vibration"], 0, 100)
            if timestamp(sample["timestamp"]) <= at:
                samples.append(sample)
        samples.sort(key=lambda s: timestamp(s["timestamp"]))
        if not samples:
            missing.append("telemetry_before_cutoff")
        elif (at - timestamp(samples[-1]["timestamp"])).total_seconds() > 30:
            missing.append("stale_telemetry")
    # History is scoped to the component and available inspection time.
    history = []
    for item in asset["service_history"] + asset["replacement_events"]:
        if item["component_id"] != asset["component_id"]:
            raise ValueError("cross-component history")
        if timestamp(item["timestamp"]) <= at:
            history.append(item)
    if case.get("ground_truth_status") != "resolved":
        missing.append("ground_truth_uncertainty")
    return {"case": case, "pixels": pixels, "samples": samples, "history": history,
            "missing": sorted(set(missing)), "evidence_sha256": digest(encoded(case))}


def append_event(events, kind, body):
    event = {"sequence": len(events), "previous_sha256": events[-1]["sha256"] if events else "0" * 64,
             "kind": kind, "body": body}
    event["sha256"] = digest(encoded(event))
    events.append(event)


def verify_events(events):
    rebuilt = []
    for event in events:
        append_event(rebuilt, event["kind"], event["body"])
        if event != rebuilt[-1]:
            raise ValueError("inspection event chain changed")
    if not events:
        raise ValueError("empty inspection event chain")
