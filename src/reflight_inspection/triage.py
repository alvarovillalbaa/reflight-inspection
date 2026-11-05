"""Transparent image/telemetry comparators and frozen empirical calibration."""

from statistics import median

from .evidence import digest, encoded

ARMS = ("checklist", "visual", "telemetry", "multimodal", "uncertainty")
SCORE_ARMS = ARMS[1:4]


def image_features(pixels):
    if pixels is None:
        return {"score": 0.0, "regions": []}
    width, height, values = pixels
    background = median(values)
    mask = {i for i, p in enumerate(values) if background - p >= 24}
    regions = []
    while mask:
        start = min(mask)
        mask.remove(start)
        stack, component = [start], [start]
        while stack:
            i = stack.pop()
            x, y = i % width, i // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                j = ny * width + nx
                if 0 <= nx < width and 0 <= ny < height and j in mask:
                    mask.remove(j)
                    stack.append(j)
                    component.append(j)
        xs, ys = [i % width for i in component], [i // width for i in component]
        box = [min(xs), min(ys), max(xs) + 1, max(ys) + 1]
        length = max(box[2] - box[0], box[3] - box[1])
        contrast = sum(background - values[i] for i in component) / len(component)
        score = min(1.0, length / 18 * contrast / 80)
        if len(component) >= 3:
            regions.append({"box_px": box, "score": round(score, 10)})
    regions.sort(key=lambda r: (-r["score"], r["box_px"]))
    return {"score": max((r["score"] for r in regions), default=0.0), "regions": regions}


def features(evidence):
    visual = image_features(evidence["pixels"])
    if evidence["samples"]:
        latest = evidence["samples"][-1]
        telemetry = min(1.0, max(0.0, (latest["temperature"] - 315) / 30,
                                 (latest["vibration"] - 2) / 7))
    else:
        telemetry = 0.0
    v = visual["score"]
    return {"visual": v, "telemetry": round(telemetry, 10),
            "multimodal": round(1 - (1 - v) * (1 - telemetry), 10),
            "regions": visual["regions"]}


def fit_threshold(rows, arm, false_call_limit=0.1):
    """Validation-only ROC choice: sensitivity subject to negative false-call cap."""
    negatives = [r for r in rows if not r["significant"]]
    positives = [r for r in rows if r["significant"]]
    if not negatives or not positives:
        raise ValueError("both validation label classes required")
    thresholds = sorted({0.0, 1.0000001, *(r["features"][arm] for r in rows)})
    candidates = []
    for threshold in thresholds:
        false_calls = sum(r["features"][arm] >= threshold for r in negatives) / len(negatives)
        sensitivity = sum(r["features"][arm] >= threshold for r in positives) / len(positives)
        if false_calls <= false_call_limit:
            candidates.append((sensitivity, -false_calls, threshold))
    return max(candidates)[2]


def probability(score, bins):
    return bins[min(4, max(0, int(score * 5)))]["probability"]


def fit(validation_rows, protocol, calibration_rows=None):
    calibration_rows = validation_rows if calibration_rows is None else calibration_rows
    result = {"model_version": "ae07-transparent-v1", "protocol_sha256": digest(encoded(protocol)),
              "thresholds": {}, "calibration": {}, "review_probability_interval": None,
              "known_domains": protocol["known_domains"], "false_call_limit": protocol["false_call_limit"]}
    for arm in SCORE_ARMS:
        result["thresholds"][arm] = fit_threshold(validation_rows, arm, protocol["false_call_limit"])
        bins = []
        for i in range(5):
            members = [r for r in calibration_rows if min(4, int(r["features"][arm] * 5)) == i]
            # Laplace smoothing; this is conditional synthetic calibration, not POD.
            bins.append({"count": len(members), "positives": sum(r["significant"] for r in members),
                         "probability": (1 + sum(r["significant"] for r in members)) / (2 + len(members))})
        result["calibration"][arm] = bins
    candidates = []
    for width in protocol["review_width_candidates"]:
        reviewed = missed = significant = 0
        for row in validation_rows:
            score = row["features"]["multimodal"]
            p = probability(score, result["calibration"]["multimodal"])
            review = abs(p - 0.5) <= width
            reviewed += review
            significant += row["significant"]
            missed += row["significant"] and not review and score < result["thresholds"]["multimodal"]
        if reviewed / len(validation_rows) <= protocol["calibration_review_cap"]:
            candidates.append((missed / significant, reviewed / len(validation_rows), width))
    width = min(candidates)[2]
    result["review_probability_interval"] = [0.5 - width, 0.5 + width]
    return result


def predict(evidence, model, arm):
    if arm not in ARMS or model.get("model_version") != "ae07-transparent-v1":
        raise ValueError("unknown arm/model")
    f = features(evidence)
    image = evidence["case"].get("image")
    domain = (image or {}).get("camera", "missing") + "/" + (image or {}).get("lighting", "missing")
    ood = domain not in model["known_domains"] or evidence["case"]["asset"]["material"] != "aluminum-surrogate"
    score_arm = "multimodal" if arm in ("checklist", "uncertainty") else arm
    score = f[score_arm]
    if arm == "checklist":
        flagged = f["visual"] >= 0.35 or f["telemetry"] >= 0.5 or bool(evidence["history"])
        p = None
    else:
        flagged = score >= model["thresholds"][score_arm]
        p = probability(score, model["calibration"][score_arm])
    low, high = model["review_probability_interval"]
    uncertain = arm == "uncertainty" and (ood or p is None or low <= p <= high)
    review = bool(evidence["missing"]) or uncertain or arm == "checklist"
    regions = []
    if arm != "telemetry" and flagged:
        threshold = 0.35 if arm == "checklist" else model["thresholds"]["visual"]
        regions = [r for r in f["regions"] if r["score"] >= threshold]
    return {"arm": arm, "model_version": model["model_version"], "inference_version": "ae07-triage-v2", "flagged": bool(flagged),
            "probability": p, "confidence_semantics": "validation-bin Laplace-smoothed synthetic significant-indication frequency" if p is not None else "uncalibrated checklist",
            "calibration_applicable": not ood, "out_of_domain": ood, "features": f,
            "regions": regions, "abstained": bool(uncertain), "review_required": bool(flagged or review),
            "route": "investigate" if flagged else "review" if review else "no_anomaly_found",
            "missing": evidence["missing"]}
