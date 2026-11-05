"""Evidence-grounded templates, with independent structural grounding checks."""

from copy import deepcopy

from .evidence import append_event, digest, encoded, verify_events


def packet(evidence, prediction):
    case = evidence["case"]
    image = case.get("image")
    scale = (image or {}).get("scale_m_per_pixel")
    # A pixel extent becomes an image-plane estimate only with calibration.
    usable_scale = scale if image and image.get("calibration_ref") and "configuration" not in evidence["missing"] else None
    findings = []
    for region in prediction["regions"]:
        box = region["box_px"]
        extent = max(box[2] - box[0], box[3] - box[1])
        findings.append({"type": "visible_surface_indication", "box_px": box,
                         "image_sha256": image["sha256"],
                         "image_plane_extent_m": extent * usable_scale if usable_scale is not None else None,
                         "size_semantics": "image-plane bounding extent; not a physical crack measurement"})
    report = {"schema_version": "ae07-packet-v1", "case_id": case["case_id"],
              "asset_id": case["asset"]["asset_id"], "component_id": case["asset"]["component_id"],
              "configuration": case["asset"]["configuration"], "inspection_time": case["inspection_time"],
              "procedure_ref": case["procedure_ref"], "evidence_sha256": evidence["evidence_sha256"],
              "observations": {"image": image, "telemetry": case.get("telemetry"), "available_history": evidence["history"]},
              "missing_required_evidence": evidence["missing"], "evidence_complete": not evidence["missing"],
              "triage": deepcopy(prediction), "findings": findings,
              "whole_component_clearance": "not_assessed", "maintenance_release": "not_authorized",
              "reviewer_disposition": "pending", "reviewer_ref": None,
              "summary": "Investigation recommended." if prediction["flagged"] else "No anomaly detected by this comparator.",
              "limitations": ["Synthetic calibration; no probability-of-detection or airworthiness claim",
                              "Evidence completeness is distinct from detection and maintenance authorization",
                              "Telemetry flags are component-level signals without defect localization"]}
    report["summary"] += " Evidence incomplete; required review." if evidence["missing"] else " Declared evidence fields complete."
    events = []
    append_event(events, "ingested", {"evidence_sha256": evidence["evidence_sha256"]})
    append_event(events, "triaged", {"model_version": prediction["model_version"], "prediction_sha256": digest(encoded(prediction))})
    append_event(events, "packet_created", {"packet_sha256": digest(encoded(report))})
    report["events"] = events
    return report


def validate_packet(report, evidence, prediction):
    """Regenerate from bound evidence, excluding labels and narrative assertions."""
    verify_events(report["events"])
    expected = packet(evidence, prediction)
    if report != expected:
        raise ValueError("unsupported or changed packet content")
    return True


def record_review(report, reviewer_ref, disposition):
    """Append a scoped research review. Even a reviewed packet cannot authorize flight."""
    if not reviewer_ref or disposition not in ("investigate", "request_evidence", "research_review_complete"):
        raise ValueError("invalid research reviewer disposition")
    verify_events(report["events"])
    body = {key: value for key, value in report.items() if key != "events"}
    if len(report["events"]) != 3 or report["events"][-1]["kind"] != "packet_created" or report["events"][-1]["body"]["packet_sha256"] != digest(encoded(body)):
        raise ValueError("review requires the original unmodified pending packet")
    result = deepcopy(report)
    append_event(result["events"], "review_disposition", {"reviewer_ref": reviewer_ref, "disposition": disposition,
                                                        "packet_sha256": digest(encoded(report))})
    result["reviewer_ref"] = reviewer_ref
    result["reviewer_disposition"] = disposition
    return result
