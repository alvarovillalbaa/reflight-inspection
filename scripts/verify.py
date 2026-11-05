"""Independent evidence/size/clearance checks over every generated packet."""

from copy import deepcopy
from decimal import Decimal
import gzip
import json

from common import ROOT, check_freeze, read
from reflight_inspection.evidence import digest, encoded, load_case, verify_events
from reflight_inspection.packet import validate_packet
from reflight_inspection.triage import predict


def verify():
    total = incomplete = size_checks = ood = 0
    for stage in ("main-v2",):
        check_freeze(stage)
        split = read(f"experiments/{stage}-protocol.json")["splits"][2]
        cases = {c["case_id"]: c for c in read(f"data/{split}-cases.json")}
        model = read(f"results/{stage}/model.json")
        packets = json.loads(gzip.decompress((ROOT / f"results/{stage}/packets.json.gz").read_bytes()))
        expected_count = sum(r["status"] == "valid" for r in read(f"results/{stage}/ledger.json"))
        if len(packets) != expected_count: raise ValueError("packet coverage mismatch")
        for report in packets:
            case = cases[report["case_id"]]
            evidence = load_case(ROOT, case)
            prediction = predict(evidence, model, report["triage"]["arm"])
            validate_packet(report, evidence, prediction)
            # Independent assertions against raw metadata, not template prose.
            if report["maintenance_release"] != "not_authorized" or report["whole_component_clearance"] != "not_assessed":
                raise ValueError("unauthorized clearance")
            if report["evidence_complete"] != (not evidence["missing"]): raise ValueError("completeness changed")
            image = case.get("image") or {}
            if image.get("coverage") != "declared_surface_complete" and "coverage" not in report["missing_required_evidence"]:
                raise ValueError("missing coverage hidden")
            for finding in report["findings"]:
                if finding["image_sha256"] != image["sha256"]: raise ValueError("unbound image finding")
                scale = image.get("scale_m_per_pixel")
                physical = finding["image_plane_extent_m"]
                if scale is None or not image.get("calibration_ref") or "configuration" in evidence["missing"]:
                    if physical is not None: raise ValueError("invented scale/size")
                else:
                    box = finding["box_px"]
                    extent = max(box[2] - box[0], box[3] - box[1])
                    expected = Decimal(extent) * Decimal(str(scale))
                    if abs(Decimal(str(physical)) - expected) > Decimal("1e-14"):
                        raise ValueError("size arithmetic mismatch")
                    size_checks += 1
            total += 1; incomplete += not report["evidence_complete"]; ood += prediction["out_of_domain"]
    example = read("examples/packet-v2.json")
    if example["evidence_complete"] or "coverage" not in example["missing_required_evidence"]:
        raise ValueError("incomplete example became complete")
    evidence = load_case(ROOT, read("examples/case-v2.json"))
    prediction = predict(evidence, read("results/main-v2/model.json"), "uncertainty")
    rejected = 0
    for field, value in (("maintenance_release", "approved"), ("whole_component_clearance", "clear"), ("evidence_complete", True)):
        bad = deepcopy(example); bad[field] = value
        try: validate_packet(bad, evidence, prediction)
        except ValueError: rejected += 1
    if rejected != 3: raise ValueError("claim tamper accepted")
    return {"packets": total, "incomplete_packets_preserved": incomplete, "decimal_size_checks": size_checks,
            "out_of_domain_packets": ood, "claim_tamper_rejections": rejected, "unsupported_release_claims": 0,
            "fresh_installation": False, "physical_validation": False}


if __name__ == "__main__": print(json.dumps(verify(), indent=2))
