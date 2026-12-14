"""Bind the AE-05 area payload and evaluate the archive one prefix at a time."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from closure import close, forward

HERE = Path(__file__).resolve().parent
PRODUCER = HERE.parents[2]/"propulsion-durability"
RECEIPT = "docs/results/2026/11-26/crack-front-pair-bounds-verification.json"
ARTIFACT = "successors/crack-front-pair-bounds-v1/results/pair-bounds.json"
FILES = ("README.md", "protocol.json", "run_prefix.py", "closure.py", "audit_prefix.py", "tests/test_closure.py")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def rational(value):
    require(type(value) in (str,int), "exact rational quantity")
    return Q(value)


def decode(payload, plan, freeze):
    fields = {"kind": "projected_area_difference_hulls", "version": plan["producer_version"],
              "evidence_use": "research_only", "dataset_doi": plan["dataset_doi"], "specimen": plan["specimen"],
              "moment_Nm": plan["moment_Nm"], "area_unit": "mm2", "clock_unit": "cycle",
              "cycles": plan["cycles"], "retreat_per_transition_mm": plan["retreat_per_transition_mm"], "freeze_sha256": freeze}
    dimensions = {"observed_span_mm": "span_mm", "axial_error_mm": "axial_error_mm",
                  "camera_radius_mm": "camera_radius_mm", "drift_per_transition_mm": "drift_per_transition_mm"}
    extra = {"pairs", "retreat_receipt_sha256", "source_profile_rows", "probe_sites_mm", "fit_rise_fall_diameter"}
    require(payload.keys() == set(fields)|set(dimensions)|extra and all(payload[k] == v for k,v in fields.items()),
            "research-only producer version, specimen, units, and cycle roster")
    require(all(rational(payload[data]) == rational(plan[rule]) for data,rule in dimensions.items()), "matched span and uncertainty parameters")
    probes = tuple(map(rational, payload["probe_sites_mm"]))
    fit = tuple(map(rational, payload["fit_rise_fall_diameter"]))
    box = Q(plan["camera_radius_mm"])
    require(len(fit) == 3 and min(fit) >= 0 and len(probes) == 3 and sorted(set(probes)) == list(probes) and
            probes[0] > box and probes[-1]+box < Q(plan["span_mm"]), "valid registered directional tube")
    clock = payload["cycles"]
    require(all(type(t) is int and t >= 0 for t in clock) and list(sorted(set(clock))) == clock, "strict increasing causal clock")
    levels = plan["retreat_per_transition_mm"]
    models = plan["translation_models"]
    compiled = {r: {m:{} for m in models} for r in levels}
    by_cycle = {t: i for i,t in enumerate(clock)}
    for row in payload["pairs"]:
        require(set(row) == {"earlier_cycle", "later_cycle", "transitions", "relative_cap_mm", "bounds_mm2"}, "pair contains bounds and metadata only")
        a, b = row["earlier_cycle"], row["later_cycle"]
        require(type(a) is int and type(b) is int and a in by_cycle and b in by_cycle and a<b, "known ordered pair endpoints")
        i, j = by_cycle[a], by_cycle[b]
        require(type(row["transitions"]) is int and row["transitions"] == j-i, "exact transition count")
        caps = {"independent": 2*box, "bounded_drift": min(2*box,(j-i)*Q(plan["drift_per_transition_mm"])), "shared": Q(0)}
        require(caps == {k:rational(v) for k,v in row["relative_cap_mm"].items()}, "cumulative relative shift cap")
        require(row["bounds_mm2"].keys() == compiled.keys(), "complete declared retreat grid")
        prior = {}
        for level in levels:
            cell = row["bounds_mm2"][level]
            require(cell.keys() == set(models), "complete declared registration models")
            for model in models:
                seen = compiled[level][model]
                lo, hi = map(rational, cell[model])
                require(lo <= hi and (i,j) not in seen, "valid unique interval for each pair")
                require(model not in prior or lo <= prior[model][0] <= prior[model][1] <= hi, "retreat hulls nest")
                prior[model] = seen[i,j] = (lo,hi)
            broad, drift, shared = (prior[k] for k in ("independent", "bounded_drift", "shared"))
            require(broad[0] <= drift[0] <= shared[0] <= shared[1] <= drift[1] <= broad[1], "registration hulls nest")
    expected = set(combinations(range(len(clock)),2))
    require(all(pairs.keys() == expected for block in compiled.values() for pairs in block.values()), "all 28 unique pairs")
    return compiled


def bind(plan):
    receipt = PRODUCER/RECEIPT
    artifact = PRODUCER/ARTIFACT
    require(digest(receipt) == plan["producer_receipt_sha256"], "pinned AE-05 verification")
    evidence = read(receipt)
    require(evidence["status"] == "PASS" and evidence["study"] == plan["producer_version"] and
            evidence["dataset_doi"] == plan["dataset_doi"] and evidence["artifact"]["path"] == ARTIFACT,
            "compatible verified producer receipt")
    require(digest(artifact) == plan["producer_artifact_sha256"] == evidence["artifact"]["sha256"], "pinned AE-05 payload bytes")
    for path,pin in evidence["files_sha256"].items():
        require(digest(PRODUCER/path) == pin, f"unchanged AE-05 capture file {path}")
    return decode(read(artifact), plan, evidence["freeze_sha256"])


def score(plan, source, pin):
    clock = plan["cycles"]
    results = {}
    for level, arms in source.items():
        groups = {}
        for key,pairs in arms.items():
            rows = []
            for j in range(1,len(clock)):
                interval, lower_path, upper_path = close(j+1,pairs)
                lo,hi = pairs[0,j]
                chained = forward(j+1,pairs)
                require(lo <= chained <= interval[0] <= interval[1] <= hi, "ordered interval and lower bound consequences")
                rows.append({"issue_cycle": clock[j], "baseline_cycle": clock[0], "direct_mm2": (lo,hi), "forward_lower_mm2": chained,
                             "closure_mm2": interval, "lower_path_cycles": tuple(clock[i] for i in lower_path),
                             "upper_reverse_path_cycles": tuple(clock[i] for i in upper_path)})
            measured = {"direct": "direct_mm2", "closure": "closure_mm2"}
            earliest = {k: next((r["issue_cycle"] for r in rows if r[field][0] > 0),None) for k,field in measured.items()}
            earliest["forward"] = next((r["issue_cycle"] for r in rows if r["forward_lower_mm2"] > 0),None)
            groups[key] = {"issues": rows, "first_positive_cycle": earliest,
                           "strict_lower_tightening": sum(r["closure_mm2"][0] > r["direct_mm2"][0] for r in rows),
                           "strict_upper_tightening": sum(r["closure_mm2"][1] < r["direct_mm2"][1] for r in rows),
                           "reverse_strengthens_forward": sum(r["closure_mm2"][0] > r["forward_lower_mm2"] for r in rows)}
        results[level] = groups
    return {"version": plan["version"], "freeze_sha256": pin, "research_only": True,
            "dataset_doi": plan["dataset_doi"], "specimen": plan["specimen"], "area_unit": "mm2",
            "producer_sha256": plan["producer_artifact_sha256"], "by_retreat_mm": results}


def manifest(plan):
    return {"version": plan["version"], "before_first_prefix_scores": True,
            "files_sha256": {f:digest(HERE/f) for f in FILES}}


def frozen(plan,pin):
    f=HERE/"freeze.json"
    require(pin == digest(f) and read(f) == manifest(plan), "external pin and unchanged prefix method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args=parser.parse_args()
    plan=read(HERE/"protocol.json")
    source=bind(plan)

    def save(path,obj):
        data=encode(obj)
        if args.action=="replay":
            require(path.read_bytes()==data, f"exact replay {path.name}")
        else:
            with path.open("xb") as f:
                f.write(data)

    if args.action=="freeze":
        save(HERE/"freeze.json",manifest(plan))
        print(digest(HERE/"freeze.json"))
        return
    pin=args.freeze_sha256
    frozen(plan,pin)
    folder=HERE/"results"
    if args.action=="capture":
        folder.mkdir()
    save(folder/"first-attempt.json",{"exclusive":True,"freeze_sha256":pin})
    path=folder/"study.json"
    save(path,score(plan,source,pin))
    print(json.dumps({"status":"PASS","study_sha256":digest(path)}))


if __name__=="__main__":
    main()
