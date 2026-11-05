"""Campaign-clustered paired analysis; detection, referrals and grounding separate."""

import argparse
import math
import random
from statistics import mean, stdev

from common import ROOT, check_freeze, checked, read, write
from reflight_inspection.triage import ARMS


def iou(a, b):
    area = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    total = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - area
    return area / total if total else 0


def match(regions, defects):
    pairs = sorted(((iou(r["box_px"], d["box_px"]), i, j) for i, r in enumerate(regions) for j, d in enumerate(defects)), reverse=True)
    used_regions, used_defects = set(), set()
    for overlap, i, j in pairs:
        if overlap >= 0.3 and i not in used_regions and j not in used_defects:
            used_regions.add(i); used_defects.add(j)
    return used_regions, used_defects


def records(stage):
    protocol = read(f"experiments/{stage}-protocol.json")
    split = protocol["splits"][2]
    labels = {r["case_id"]: r for r in read(f"data/{split}-labels.json")}
    cases = {r["case_id"]: r for r in read(f"data/{split}-cases.json")}
    ledger = read(f"results/{stage}/ledger.json")
    expected = {(case, arm) for case in cases for arm in ARMS}
    actual = []
    rows = []
    for row in ledger:
        label = labels[row["case_id"]]
        case = cases[row["case_id"]]
        good = row["status"] == "valid"
        prediction = row.get("prediction", {})
        arm = prediction.get("arm", row.get("arm"))
        actual.append((row["case_id"], arm))
        regions = prediction.get("regions", [])
        mr, md = match(regions, label["defects"])
        significant = int(label["significant"])
        n_defects = sum(d["severity"] == "significant" for d in label["defects"])
        caught = sum(label["defects"][j]["severity"] == "significant" for j in md)
        flagged = good and prediction["flagged"]
        review = good and prediction["review_required"]
        p = prediction.get("probability")
        rows.append({"case_id": row["case_id"], "campaign": row["campaign_id"], "arm": arm,
                     "domain": "shifted" if case["image"]["camera"] == "camera-B" else "nominal", "stratum": label["stratum"],
                     "size": "none" if not label["defects"] else "below_4mm" if not significant else "4_to_6mm" if max(d["size_m"] for d in label["defects"]) <= 0.006 else "over_6mm",
                     "n": 1, "sig": significant, "negative": 1 - significant, "tp": int(flagged and significant),
                     "false_call": int(flagged and not significant), "defects": n_defects, "caught_defects": caught,
                     "unmatched_regions": len(regions) - len(mr), "review": int(review), "abstain": int(prediction.get("abstained", False)),
                     "missed_referral": int(significant and not flagged and review),
                     "unresolved": int(significant and not flagged), "unrouted_miss": int(significant and not flagged and not review),
                     "complete": int(good and not prediction["missing"]), "failed": int(not good),
                     "brier_sum": (p - significant) ** 2 if p is not None else 0,
                     "calibrated_n": int(p is not None), "probability": p, "calibration_applicable": prediction.get("calibration_applicable", False),
                     "document_review_units_estimate": 4 + len(regions) + len(prediction.get("missing", []))})
    if set(actual) != expected or len(actual) != len(expected):
        raise ValueError("scheduled matrix incomplete or duplicated")
    return rows


METRICS = {"component_sensitivity": ("tp", "sig"), "localized_defect_sensitivity": ("caught_defects", "defects"),
           "false_call_fraction": ("false_call", "negative"), "false_regions_per_inspection": ("unmatched_regions", "n"),
           "review_fraction_estimate": ("review", "n"), "abstention_fraction": ("abstain", "n"),
           "unflagged_significant_referral_fraction": ("missed_referral", "sig"), "unresolved_significant_fraction": ("unresolved", "sig"),
           "unrouted_missed_significant_fraction": ("unrouted_miss", "sig"), "packet_completeness_fraction": ("complete", "n"),
           "brier": ("brier_sum", "calibrated_n"), "document_review_units_estimate": ("document_review_units_estimate", "n")}


def quantile(values, q):
    values = sorted(values)
    position = (len(values) - 1) * q
    low = int(position); fraction = position - low
    return values[low] * (1 - fraction) + values[min(low + 1, len(values) - 1)] * fraction


def estimate(rows, numerator, denominator, level=0.95, repetitions=1200):
    groups = sorted({r["campaign"] for r in rows})
    sums = [(sum(r[numerator] for r in rows if r["campaign"] == group), sum(r[denominator] for r in rows if r["campaign"] == group)) for group in groups]
    num = sum(a for a, _ in sums); den = sum(b for _, b in sums)
    if not den:
        return {"value": None, "interval": None, "denominator": 0, "campaigns": len(groups)}
    rng = random.Random(707)
    values = []
    for _ in range(repetitions):
        sample = rng.choices(sums, k=len(sums))
        d = sum(b for _, b in sample)
        if d: values.append(sum(a for a, _ in sample) / d)
    alpha = (1 - level) / 2
    return {"value": num / den, "interval": [quantile(values, alpha), quantile(values, 1 - alpha)],
            "confidence_level": level, "denominator": den, "campaigns": len(groups), "method": "paired campaign percentile bootstrap"}


def contrast(rows, a, b, metric, level=0.95, domain=None):
    subset = [r for r in rows if domain is None or r["domain"] == domain]
    campaigns = sorted({r["campaign"] for r in subset})
    num, den = METRICS[metric]
    by_group = {}
    for group in campaigns:
        by_group[group] = {}
        for arm in (a, b):
            members = [r for r in subset if r["campaign"] == group and r["arm"] == arm]
            by_group[group][arm] = (sum(r[num] for r in members), sum(r[den] for r in members))
    def difference(groups):
        values = []
        for arm in (a, b):
            n = sum(by_group[g][arm][0] for g in groups); d = sum(by_group[g][arm][1] for g in groups)
            values.append(n / d if d else None)
        return values[0] - values[1] if None not in values else None
    rng = random.Random(1707)
    draws = [difference(rng.choices(campaigns, k=len(campaigns))) for _ in range(2400)]
    draws = [v for v in draws if v is not None]
    alpha = (1 - level) / 2
    return {"a": a, "b": b, "metric": metric, "domain": domain or "all", "difference": difference(campaigns),
            "interval": [quantile(draws, alpha), quantile(draws, 1 - alpha)] if draws else None,
            "confidence_level": level, "independent_campaigns": len(campaigns)}


def analyze(stage):
    check_freeze(stage)
    rows = records(stage)
    output = {"study": read(f"experiments/{stage}-protocol.json")["protocol_id"], "evidence_class": "synthetic_fixture", "arms": {}, "strata": [], "calibration_bins": []}
    for arm in ARMS:
        selected = [r for r in rows if r["arm"] == arm]
        output["arms"][arm] = {metric: estimate(selected, *keys) for metric, keys in METRICS.items()}
        output["arms"][arm]["failed"] = sum(r["failed"] for r in selected)
        for field in ("domain", "stratum", "size"):
            for value in sorted({r[field] for r in selected}):
                group = [r for r in selected if r[field] == value]
                output["strata"].append({"arm": arm, "factor": field, "level": value, "n": len(group),
                                         **{metric: estimate(group, *METRICS[metric], repetitions=500) for metric in ("component_sensitivity", "localized_defect_sensitivity", "false_call_fraction", "review_fraction_estimate", "abstention_fraction", "brier")}})
        for i in range(5):
            members = [r for r in selected if r["probability"] is not None and min(4, int(r["probability"] * 5)) == i]
            output["calibration_bins"].append({"arm": arm, "bin": i, "count": len(members),
                                                "mean_probability": mean(r["probability"] for r in members) if members else None,
                                                "observed_frequency": mean(r["sig"] for r in members) if members else None,
                                                "out_of_domain_count": sum(not r["calibration_applicable"] for r in members)})
    h1 = [contrast(rows, "multimodal", baseline, "component_sensitivity", level=0.975) for baseline in ("visual", "telemetry")]
    h2 = contrast(rows, "uncertainty", "multimodal", "unrouted_missed_significant_fraction", domain="shifted" if stage.startswith("main") else None)
    workload = contrast(rows, "uncertainty", "checklist", "review_fraction_estimate")
    output["hypotheses"] = {"H1": {"contrasts": h1, "fixed_false_call_budget_met_on_test": all(output["arms"][a]["false_call_fraction"]["value"] <= 0.1 for a in ("visual", "telemetry", "multimodal")),
                                      "useful_superiority": all(c["interval"][0] >= 0.05 for c in h1)},
                            "H2": {"referral_contrast": h2, "interpretation": "routing proxy only; no reviewer defect-detection outcome"},
                            "H3": {"grounding": "all successful packets independently regenerated; deliberate edits tested separately", "human_documentation_time": "not_measured"}}
    sensitivity = output["arms"]["uncertainty"]["component_sensitivity"]
    output["target_95_percent"] = {"sensitivity": sensitivity, "interval_lower_at_least_95_percent": sensitivity["interval"][0] >= 0.95,
                                   "paired_review_workload": workload, "physical_detection_claim": False}
    output["accounting"] = {"scheduled": len(rows), "attempted": len(rows), "unattempted": 0, "failed": sum(r["failed"] for r in rows),
                             "independent_campaigns": len({r["campaign"] for r in rows}), "case_count": len({r["case_id"] for r in rows})}
    output["limitations"] = ["Selected synthetic mixture; no physical POD, a90/95 or measured human savings", "Bootstrap may be degenerate in deterministic strata; no rare-event reliability bound",
                              "OOD calibration numbers retained diagnostically, explicitly inapplicable", "Telemetry has no defect localization", "No independent qualified label assessment"]
    return output


def planning():
    rows = records("pilot")
    groups = sorted({r["campaign"] for r in rows})
    differences = []
    for group in groups:
        values = []
        for arm in ("uncertainty", "checklist"):
            members = [r for r in rows if r["campaign"] == group and r["arm"] == arm]
            values.append(mean(r["review"] for r in members))
        differences.append(values[0] - values[1])
    sigma = stdev(differences)
    required = math.ceil((1.96 * sigma / 0.1) ** 2)
    n = min(64, max(32, required))
    return {"pilot_campaigns": len(groups), "pilot_paired_review_difference_sd": sigma, "halfwidth_goal": 0.1,
            "normal_approximation_campaigns": required, "selected_main_campaigns": n, "minimum_diversity_floor": 32,
            "maximum_resource_cap": 64, "precision_capped": required > 64, "approximation_only": True,
            "rare_defect_sensitivity_power": "not established; selected mixture and target failure retained"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("stage", choices=("main-v2",)); p.add_argument("--check", action="store_true"); a = p.parse_args()
    if a.stage == "plan": checked("experiments/sample-size.json", planning(), a.check)
    else:
        obj = analyze(a.stage); checked(f"reports/{a.stage}/analysis.json", obj, a.check)
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="680" height="230"><rect width="680" height="230" fill="white"/><text x="12" y="22">Synthetic component sensitivity and estimated review fraction</text>'
        for i, arm in enumerate(ARMS):
            sensitivity = obj["arms"][arm]["component_sensitivity"]["value"]
            review = obj["arms"][arm]["review_fraction_estimate"]["value"]
            y = 40 + i * 35
            svg += f'<text x="12" y="{y+12}">{arm}</text><rect x="130" y="{y}" width="{sensitivity*360:.6f}" height="12" fill="#2463a6"/><rect x="130" y="{y+14}" width="{review*360:.6f}" height="8" fill="#c26d29"/><text x="505" y="{y+13}">{sensitivity:.3f} / {review:.3f}</text>'
        svg += '</svg>\n'
        path = ROOT / f"reports/{a.stage}/sensitivity.svg"
        if a.check:
            if path.read_text() != svg: raise ValueError("figure mismatch")
        else: path.write_text(svg)
        print(obj["accounting"])
