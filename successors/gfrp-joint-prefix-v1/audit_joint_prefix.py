"""Independently verify the conditional catalogue and causal issue decisions."""

import argparse
from fractions import Fraction as Q
import json

from run_joint_prefix import HERE, bind, digest, encode, frozen, read, require


def check(plan,pin,bound,result):
    old,pairs,_,payload = bound
    clock=old["cycles"]
    require({k:v for k,v in result.items() if k != "by_retreat_mm"} ==
            {"version":plan["version"],"freeze_sha256":pin,"research_only":True,"specimen":old["specimen"],
             "area_unit":"mm2","baseline_cycle":clock[0],"joint_artifact_sha256":plan["joint_artifact_sha256"]},
            "same prefix study and exact producer lineage")
    require(set(result["by_retreat_mm"]) == set(old["retreat_per_transition_mm"]), "complete retreat results")
    cases = requests = 0
    limit=Q(old["camera_radius_mm"])
    for retreat,records in result["by_retreat_mm"].items():
        expected_rows = []
        earliest = {}
        for j,c in enumerate(clock[1:],1):
            active = {"endpoint":{},"joint":{}}
            for label in plan["linear_drift_mm_per_transition"]:
                row=payload["by_drift"][label][retreat][j-1]
                require(row["issue_cycle"] == c, "select frame at the actual issue")
                rate=Q(label)
                fit_low=max(-limit-i*rate for i in range(j+1))
                fit_high=min(limit-i*rate for i in range(j+1))
                for key in active:
                    item=row[key]
                    if fit_low > fit_high:
                        require(item["status"] == "empty_shift_domain", "empty observed camera trajectory")
                    elif item["status"] == "bounded":
                        lo,hi=map(Q,item["area_interval_mm2"])
                        for field in ("lower_initial_shift_mm","upper_initial_shift_mm"):
                            initial=Q(item[field])
                            require(all(abs(initial+i*rate)<=limit for i in range(j+1)), "entire prefix shift witness respects the box")
                            requests+=1
                        active[key][label]=(lo,hi)
                    else:
                        witness=item["conflict"]
                        observed={0,j} if key=="endpoint" else set(range(j+1))
                        require(item["status"] == "incompatible_fronts" and
                                {witness["earlier"],witness["later"]} <= observed and Q(witness["excess_mm"])>0,
                                "geometry refusal cites only available frames")
                    cases+=1
            row = {"issue_cycle":c,"shared_pair_mm2":pairs[retreat]["shared"][0,j],
                   "shared_joint_mm2":active["joint"]["0"],"bounded_drift_pair_mm2":pairs[retreat]["bounded_drift"][0,j]}
            for key,domain in active.items():
                bounds=list(domain.values())
                row[key+"_catalogue_mm2"]=(sorted(a for a,_ in bounds)[0],sorted(b for _,b in bounds)[-1])
                row[key+"_admitted_rates"]=list(domain)
            for field in row:
                if field.endswith("_mm2"):
                    name=field[:-4]
                    if name not in earliest:
                        earliest[name]=None
                    if earliest[name] is None and row[field][0]>0:
                        earliest[name]=c
            expected_rows.append(row)
        expected={"issues":expected_rows,"first_positive_cycle":earliest,
                  "strict_joint_catalogue_tightenings":sum(r["joint_catalogue_mm2"]!=r["endpoint_catalogue_mm2"] for r in expected_rows),
                  "strict_catalogue_vs_bounded_pair_tightenings":sum(r["joint_catalogue_mm2"]!=r["bounded_drift_pair_mm2"] for r in expected_rows)}
        require(encode(records) == encode(expected), "independent catalogue intervals and first positive cycles")
    return {"independent_case_status_checks":cases,"same_trajectory_shift_witnesses_checked":requests,"issue_and_retreat_comparisons":49}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256",required=True)
    pin=parser.parse_args().freeze_sha256
    plan=read(HERE/"protocol.json")
    frozen(plan,pin)
    report=HERE/"results/study.json"
    require(read(report.with_name("first-attempt.json"))=={"exclusive":True,"freeze_sha256":pin},"pinned exclusive joint attempt")
    stats=check(plan,pin,bind(plan),read(report))
    print(json.dumps({"status":"PASS","study_sha256":digest(report),**stats}))


if __name__=="__main__":
    main()
