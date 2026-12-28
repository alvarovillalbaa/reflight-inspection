"""Refuse foreign telemetry before deriving target-component inspection features."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from reflight_inspection import evidence as original
from reflight_inspection.packet import packet, validate_packet
from reflight_inspection.triage import predict

VERSION = "ae07-identity-bound/1.0.0"
HERE = Path(__file__).resolve().parent
ROOT = Path(original.__file__).resolve().parents[2]
BASELINE = {
    "src/reflight_inspection/evidence.py": "bbd88445af2488d16c15bbc20b0c378493db484e601c3ef0a512f496fa7f41db",
    "src/reflight_inspection/triage.py": "bb4d443a97f9e412529921d39578c2978afdc0839f2bc12228ddca9be4e4f075",
    "src/reflight_inspection/packet.py": "08782e9f15cf10b54a5c8d2633e9f14e3bc8bed52c4a54ca6b726421b34f204c",
    "experiments/main-v2-protocol.json": "e48a8347a4032ef470d9dc16fa80c197f5164c7ffad47df558c46392adce8b9c",
    "experiments/main-v2-freeze.json": "813bb6163f39b7176a1f2159b6c14847262714bd953e928f291c3f76e21e6d83",
}


def source_binding():
    for path, expected in BASELINE.items():
        if original.digest((ROOT / path).read_bytes()) != expected:
            raise ValueError("unsupported original source/protocol: " + path)
    return {**BASELINE, "successor/identity_bound.py": original.digest(Path(__file__).read_bytes())}


def load_case(root, case):
    """Preserve missing telemetry, but never score unknown/foreign identity as target data."""
    source_binding()
    case = deepcopy(case)
    if not isinstance(case, dict):
        raise ValueError("case must be an object")
    asset = case.get("asset")
    if not isinstance(asset, dict):
        raise ValueError("target asset identity required")
    for name in ("component_id", "configuration"):
        if not isinstance(asset.get(name), str) or not asset[name].strip():
            raise ValueError("nonempty target identity required: " + name)
    telemetry = case.get("telemetry")
    if telemetry is not None:
        if not isinstance(telemetry, dict):
            raise ValueError("telemetry reference must be an object")
        raw = original.resolve(root, telemetry["path"]).read_bytes()
        if original.digest(raw) != telemetry["sha256"]:
            raise ValueError("telemetry digest mismatch")
        record = json.loads(raw)
        if not isinstance(record, dict):
            raise ValueError("telemetry record must be an object")
        for name in ("component_id", "configuration"):
            if not isinstance(record.get(name), str) or not record[name].strip() or record[name] != asset[name]:
                raise ValueError("telemetry target identity mismatch: " + name)
    # The original hash check runs again on ingestion; a changed file cannot bypass
    # this preflight by keeping the caller's original digest.
    return original.load_case(root, case)


def inspect(root, case, model, arm="uncertainty"):
    """Return a source/input/model-bound packet; no maintenance or physical authority."""
    case, model = deepcopy((case, model))
    sources = source_binding()
    admitted = load_case(root, case)
    prediction = predict(admitted, model, arm)
    report = packet(admitted, prediction)
    validate_packet(report, admitted, prediction)
    return {"schema_version": VERSION, "source_sha256": sources,
            "case_sha256": original.digest(original.encoded(case)),
            "model_sha256": original.digest(original.encoded(model)), "arm": arm,
            "packet": report, "physical_validation": False,
            "scope": "Target component/configuration telemetry admission; unchanged detector/calibration"}


def verify(result, root, case, model, arm="uncertainty"):
    if result != inspect(root, case, model, arm):
        raise ValueError("changed identity-bound packet or input/source/model binding")
    return True
