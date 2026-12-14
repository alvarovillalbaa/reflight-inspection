"""Check each prefix with an independent edge relaxation and its exact witnesses."""

import argparse
from fractions import Fraction as Q
from itertools import combinations
import json

from run_prefix import HERE, bind, digest, encode, frozen, read, require


def relax(edges, n, start):
    previous = [None]*n
    previous[start] = Q(0)
    for _ in range(n-1):
        current = previous.copy()
        for (x,y), w in edges.items():
            if previous[x] is not None:
                proposal = previous[x]+w
                if current[y] is None or proposal > current[y]:
                    current[y] = proposal
        previous = current
    require(all(previous[y] >= previous[x]+w for (x,y),w in edges.items()),
            "explicit feasible scalar potential and no positive cycle")
    return previous


def verify(plan, source, data):
    clock = plan["cycles"]
    result = data["by_retreat_mm"]
    require(result.keys() == source.keys(), "both results cover all registered retreat allowances")
    checked = 0
    for level, models in source.items():
        require(result[level].keys() == models.keys(), "matched registration model keys")
        for model, pairs in models.items():
            reported = result[level][model]
            flags = {"direct": [], "forward": [], "closure": []}
            lower = upper = reverse = 0
            for j, row in zip(range(1,len(clock)),reported["issues"],strict=True):
                edges = {}
                for a,b in combinations(range(j+1),2):
                    low,high = pairs[a,b]
                    edges[a,b],edges[b,a] = low,-high
                from_first = relax(edges,j+1,0)
                from_issue = relax(edges,j+1,j)
                limits = (from_first[j],-from_issue[0])
                direct = pairs[0,j]
                chains = ((0,*middle,j) for k in range(j) for middle in combinations(range(1,j),k))
                chain = max(sum(edges[a,b] for a,b in zip(p,p[1:])) for p in chains)
                require((row["baseline_cycle"],row["issue_cycle"]) == (clock[0],clock[j]), "as-of prefix time and fixed baseline")
                require(tuple(map(Q,row["direct_mm2"])) == direct and Q(row["forward_lower_mm2"]) == chain and
                        tuple(map(Q,row["closure_mm2"])) == limits, "independent scalar consequences")
                for field, start, end, score in (("lower_path_cycles",0,j,limits[0]),("upper_reverse_path_cycles",j,0,-limits[1])):
                    values = row[field]
                    require(all(type(x) is int and x in clock[:j+1] for x in values), "witness uses only earlier or current images")
                    path = [clock.index(x) for x in values]
                    require(len(path)>=2 and path[0]==start and path[-1]==end and
                            sum(edges[a,b] for a,b in zip(path,path[1:]))==score, "exact interval witness")
                for tag,x in (("direct",direct[0]),("forward",chain),("closure",limits[0])):
                    if x>0:
                        flags[tag].append(clock[j])
                lower += limits[0] > direct[0]
                upper += limits[1] < direct[1]
                reverse += limits[0] > chain
                checked += 1
            require(reported["first_positive_cycle"] == {k:min(v) if v else None for k,v in flags.items()},
                    "first strictly positive result")
            require((lower,upper,reverse)==tuple(reported[k] for k in ("strict_lower_tightening","strict_upper_tightening",
                                                                    "reverse_strengthens_forward")), "exact matched effect tally")
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256",required=True)
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    pin = args.freeze_sha256
    frozen(plan,pin)
    source = bind(plan)
    path = HERE/"results/study.json"
    data = read(path)
    require(read(path.with_name("first-attempt.json")) == {"exclusive":True,"freeze_sha256":pin}, "same exclusive capture")
    require({k:v for k,v in data.items() if k!="by_retreat_mm"} ==
            {"version":plan["version"],"freeze_sha256":pin,"research_only":True,"dataset_doi":plan["dataset_doi"],
             "specimen":plan["specimen"],"area_unit":"mm2","producer_sha256":plan["producer_artifact_sha256"]}, "research evidence provenance")
    n = verify(plan,source,data)
    print(json.dumps({"status":"PASS","study_sha256":digest(path),"prefix_intervals":n,"path_witnesses":2*n}))


if __name__ == "__main__":
    main()
