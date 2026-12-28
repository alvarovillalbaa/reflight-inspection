"""Consume exact AE-05 joint optical intervals without reopening source profiles."""

import argparse
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-prefix-area-v1")
PRODUCER = HERE.parents[2] / "propulsion-durability"
RECEIPT = "docs/results/2026/11-26/crack-front-joint-prefix-verification.json"
PAYLOAD = "successors/crack-front-joint-prefix-v1/results/prefix-bounds.json"
FILES = ("README.md","protocol.json","run_joint_prefix.py","audit_joint_prefix.py","tests/test_joint_prefix.py")
sys.path.insert(0, str(PARENT))
import run_prefix as prior
from run_prefix import digest, encode, rational, read, require
sys.path.pop(0)


def envelope(candidates):
    require(candidates, "some camera hypothesis must remain compatible")
    return min(v[0] for v in candidates), max(v[1] for v in candidates)


def decode_card(card, box, drift, index, n_probes, valid_indices):
    lower, upper = -box-min(Q(0),index*drift), box-max(Q(0),index*drift)
    state = card["status"]
    if lower > upper:
        require(card == {"status": "empty_shift_domain"}, "empty initial-shift support")
        return None
    require(tuple(map(rational,card["shift_interval_mm"])) == (lower,upper), "continuous common shift in the full prefix box")
    if state == "incompatible_fronts":
        require(set(card) == {"status","shift_interval_mm","conflict"}, "only the geometry conflict witness")
        witness = card["conflict"]
        require(set(witness) == {"earlier","later","lower_probe","upper_probe","excess_mm"} and
                all(type(witness[k]) is int and witness[k] in valid_indices for k in ("earlier","later")) and
                witness["earlier"] <= witness["later"] and
                all(type(witness[k]) is int and 0 <= witness[k] < n_probes for k in ("lower_probe","upper_probe")) and
                rational(witness["excess_mm"]) > 0, "conflict involves observed frames only")
        return None
    require(state == "bounded" and set(card) == {"status","shift_interval_mm","area_interval_mm2",
                "lower_initial_shift_mm","upper_initial_shift_mm"}, "only exact joint bounds and shift witnesses")
    a,b = map(rational,card["area_interval_mm2"])
    require(a <= b and all(lower <= rational(card[k]) <= upper for k in ("lower_initial_shift_mm","upper_initial_shift_mm")),
             "ordered endpoints and witnesses inside shift support")
    return a,b


def bind(plan):
    prior_receipt = OWNER/"docs/results/2026/11-26/gfrp-prefix-area-verification.json"
    require(digest(prior_receipt) == plan["previous_prefix_receipt_sha256"], "pinned earlier prefix verification")
    receipt = read(prior_receipt)
    require(receipt["status"] == "PASS", "accepted scalar closure")
    for name, pin in receipt["files_sha256"].items():
        require(digest(OWNER/name) == pin, f"unchanged previous prefix file {name}")
    old_plan = read(PARENT/"protocol.json")
    prior.frozen(old_plan,receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"])
    pairs = prior.bind(old_plan)
    old_report = read(PARENT/"results/study.json")
    new_receipt = PRODUCER/RECEIPT
    require(digest(new_receipt) == plan["joint_receipt_sha256"], "pinned AE-05 joint receipt")
    source = read(new_receipt)
    require(source["status"] == "PASS" and source["study"] == plan["joint_version"]
            and source["artifact"]["path"] == PAYLOAD, "compatible verified joint export")
    for name,pin in source["files_sha256"].items():
        require(digest(PRODUCER/name) == pin, f"unchanged joint producer file {name}")
    artifact = PRODUCER/PAYLOAD
    require(digest(artifact) == plan["joint_artifact_sha256"] == source["artifact"]["sha256"], "pinned joint payload bytes")
    payload = read(artifact)
    base = read(PRODUCER/prior.ARTIFACT)
    shared_metadata = ("dataset_doi","specimen","moment_Nm","area_unit","clock_unit","cycles","probe_sites_mm",
                       "fit_rise_fall_diameter","camera_radius_mm","axial_error_mm","retreat_per_transition_mm")
    different = {"kind":"joint_projected_area_prefix_hulls","version":plan["joint_version"],
                 "paired_artifact_sha256":old_plan["producer_artifact_sha256"],"freeze_sha256":source["freeze_sha256"],
                 "evidence_use":"research_only","span_mm":base["observed_span_mm"]}
    expected = {k:base[k] for k in shared_metadata} | different
    require({k:v for k,v in payload.items() if k != "by_drift"} == expected, "compatible units, specimen, fit, clock and no reference labels")
    return old_plan,pairs,old_report,payload


def score(plan,bound,pin):
    design,pairs,previous,payload = bound
    rates = plan["linear_drift_mm_per_transition"]
    allowances = design["retreat_per_transition_mm"]
    cycles = design["cycles"]
    require(set(payload["by_drift"]) == set(rates), "complete fixed-rate catalogue")
    for by_retreat in payload["by_drift"].values():
        require(set(by_retreat) == set(allowances) and all(len(v) == len(cycles)-1 for v in by_retreat.values()),
                 "complete causal prefix grid")
    records = {}
    box = Q(design["camera_radius_mm"])
    for label in allowances:
        rows = []
        for j,cycle in enumerate(cycles[1:],1):
            limited = {m:pairs[label][m][0,j] for m in ("shared","bounded_drift")}
            base = previous["by_retreat_mm"][label]["bounded_drift"]["issues"][j-1]
            require(base["issue_cycle"] == cycle and tuple(map(Q,base["direct_mm2"])) == limited["bounded_drift"],
                     "paired continuous drift and index parity")
            active = {"endpoint":{},"joint":{}}
            for key in rates:
                raw = payload["by_drift"][key][label][j-1]
                require(set(raw) == {"issue_cycle","endpoint","joint"} and raw["issue_cycle"] == cycle, "exact issue label")
                drift = Q(key)
                x,y = decode_card(raw["endpoint"],box,drift,j,3,{0,j}), decode_card(raw["joint"],box,drift,j,3,range(j+1))
                if x is not None:
                    a,b = limited["shared" if drift == 0 else "bounded_drift"]
                    require(a <= x[0] <= x[1] <= b and (drift or x == (a,b)), "nested endpoint calibration hull")
                    active["endpoint"][key] = x
                if y is not None:
                    require(x is not None and x[0] <= y[0] <= y[1] == x[1], "joint case respects the endpoint hull")
                    active["joint"][key] = y
            row = {"issue_cycle":cycle,"shared_pair_mm2":limited["shared"],"shared_joint_mm2":active["joint"]["0"],
                   "bounded_drift_pair_mm2":limited["bounded_drift"]}
            for key, admissible in active.items():
                row[key+"_catalogue_mm2"] = envelope(list(admissible.values()))
                row[key+"_admitted_rates"] = list(admissible)
            rows.append(row)
        variants = ("shared_pair","shared_joint","bounded_drift_pair","endpoint_catalogue","joint_catalogue")
        records[label] = {"issues":rows,
                          "first_positive_cycle":{k:next((r["issue_cycle"] for r in rows if r[k+"_mm2"][0]>0),None) for k in variants},
                          "strict_joint_catalogue_tightenings":sum(r["joint_catalogue_mm2"] != r["endpoint_catalogue_mm2"] for r in rows),
                          "strict_catalogue_vs_bounded_pair_tightenings":sum(r["joint_catalogue_mm2"] != r["bounded_drift_pair_mm2"] for r in rows)}
    return {"version":plan["version"],"freeze_sha256":pin,"research_only":True,"specimen":design["specimen"],
            "area_unit":"mm2","baseline_cycle":cycles[0],"joint_artifact_sha256":plan["joint_artifact_sha256"],
            "by_retreat_mm":records}


def manifest(plan):
    return {"version":plan["version"],"before_first_joint_consumer_scores":True,
            "files_sha256":{f:digest(HERE/f) for f in FILES}}


def frozen(plan,pin):
    path=HERE/"freeze.json"
    require(digest(path) == pin and read(path) == manifest(plan), "external pin and unchanged joint consumer method")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args=parser.parse_args()
    plan=read(HERE/"protocol.json")
    bound=bind(plan)

    def save(path,record):
        data=encode(record)
        if args.action=="replay":
            require(path.read_bytes()==data, f"byte-identical {path.name}")
        else:
            with path.open("xb") as out:
                out.write(data)

    if args.action=="freeze":
        file=HERE/"freeze.json"
        save(file,manifest(plan))
        print(digest(file))
        return
    pin=args.freeze_sha256
    frozen(plan,pin)
    out=HERE/"results"
    if args.action=="capture":
        out.mkdir()
    save(out/"first-attempt.json",{"freeze_sha256":pin,"exclusive":True})
    path=out/"study.json"
    save(path,score(plan,bound,pin))
    print(json.dumps({"status":"PASS","study_sha256":digest(path)}))


if __name__=="__main__":
    main()
