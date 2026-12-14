"""Replay the published simulated panel with exact bounded-signal decisions."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pod-site-quorum-v1")
sys.path.insert(0, str(PARENT))
import run as parent
from run import digest, encoded, load, require

RECEIPT = OWNER / "docs/results/2026/11-25/pod-site-quorum-verification.json"
METHOD = ("README.md", "protocol.json", "margin.py", "run_margin.py", "audit_margin.py", "tests/test_margin.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def bind():
    plan = load(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned quorum receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["artifacts_sha256"].items()),
            "accepted parent quorum evidence")
    parent_plan = load(PARENT / "protocol.json")
    parent_freeze = PARENT / "freeze.json"
    require(digest(parent_freeze) == receipt["capture"]["freeze_sha256"]
            and all(digest(PARENT / p) == h for p, h in load(parent_freeze)["files_sha256"].items()),
            "unchanged parent quorum method")
    origin, _, _ = parent.bind(parent_plan)
    origin.pdf_bytes()
    source_pin = digest(origin.TABLE)
    require(source_pin == receipt["source"]["table_sha256"] and parent_plan["censor_floor"] == plan["threshold_floor"]
            and parent_plan["primary_site_budget"] == plan["parent_budget"], "unchanged table and 1% training budget")
    study = load(PARENT / "results/study.json")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"], "table_sha256": source_pin,
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, origin, study, freeze


def claim(path, record):
    with path.open("xb") as stream:
        stream.write(encoded(record))


def admit(freeze, pin):
    require(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned quorum-margin method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(load(OUT / "first-attempt.json") == marker, "original quorum-margin capture")
    require(digest(path) == pin, "externally pinned quorum-margin result")
    return load(path)


def signal_ticks(value, scale):
    out = Q(value) * scale
    require(out.denominator == 1, "printed signal grid")
    return int(out)


def aggregate(sites, by_site, small):
    result = {}
    for label, group in (("flawed", [s for s in sites if s.flawed]), ("clean", [s for s in sites if not s.flawed]),
                         ("smallest", [s for s in sites if s.index in small])):
        states = [by_site[r.index] for r in group]
        result[label] = {state: states.count(state) for state in ("refer", "negative", "unresolved")}
    return result


def evaluate(plan, rows, folds, old, pin, bounder, fitter, classifier, limit_at):
    scale = plan["signal_ticks_per_unit"]
    floor = plan["threshold_floor"] * scale
    signals = {r.index: tuple(signal_ticks(v, scale) for v in r.signals) for r in rows}
    small = set(old["smallest_flawed_site_indices"])
    groups = {f: [r for r in rows if folds[r.code] != f] for f in set(folds.values())}
    require(len(rows) == 80 and len(groups) == 4 and all(len(s) == 10 for s in signals.values())
            and all(len(g) == 60 and sum(r.flawed for r in g) == 30 for g in groups.values()), "exact whole-specimen training roster")
    variants = {}
    for missing in plan["maximum_omissions"]:
        cases = {}
        for k in plan["quorums"]:
            bounds = {i: bounder(s, k, missing) for i, s in signals.items()}
            prior = old["budgets"][plan["parent_budget"]]["vote_rules"][str(k)]
            original = {f: signal_ticks(card["threshold"], scale) for f, card in prior["calibration"].items()}
            training = {str(f): fitter([(r.flawed, bounds[r.index]) for r in groups[f]], floor) for f in sorted(groups)}
            outputs = {}
            for method in ("inherited", "margin_calibrated"):
                by_site, at_training, minimums = {}, {}, []
                for row in rows:
                    fold = str(folds[row.code])
                    if method == "inherited":
                        threshold, radius = original[fold], 0
                    else:
                        card = training[fold]
                        threshold, radius = card.get("threshold_ticks"), card.get("radius_ticks", 0)
                    site = bounds[row.index]
                    by_site[row.index] = classifier(site, threshold, 0)
                    at_training[row.index] = classifier(site, threshold, radius)
                    minimums.append((limit_at(site, threshold, row.flawed), row.index))
                cap = min((v for v, _ in minimums), key=lambda r: -1 if r is None else r)
                outputs[method] = {
                    "complete_heldout_radius_ticks": cap,
                    "limiting_site_indices": [i for v, i in minimums if v == cap],
                    "nominal_heldout_summary": aggregate(rows, by_site, small),
                }
                if method == "margin_calibrated":
                    outputs[method]["heldout_summary_at_training_radii"] = aggregate(rows, at_training, small)
                elif missing == 0:
                    require(all((by_site[r["index"]] == "refer") == r["referred"] for r in prior["sites"]),
                            "unperturbed complete panels match the parent flags")
            cases[str(k)] = {"inherited_thresholds_ticks": original, "training": training, **outputs}
        variants[str(missing)] = cases
    return {"study": plan["study"], "freeze_sha256": pin, "signal_ticks_per_unit": scale,
            "sites": len(rows), "by_maximum_omissions": variants}


def main():
    from margin import classify, site_bounds, supported_radius, train

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, origin, old, freeze = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh quorum-margin version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    rows = origin.decode()
    result = evaluate(plan, rows, origin.folds(rows), old, args.freeze_sha256,
                      site_bounds, train, classify, supported_radius)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        require(path.read_bytes() == encoded(result), "byte-identical quorum-margin replay")
    print(digest(path))


if __name__ == "__main__":
    main()
