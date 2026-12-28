"""Certify a GFRP evidence deadline when a limited number of returns are slow."""

import argparse
from bisect import bisect_left
from collections import defaultdict
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-certificate-deadline-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-certificate-deadline-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_sparse_delay.py", "audit_sparse_delay.py", "tests/test_sparse_delay.py")

sys.path.insert(0,str(PARENT))
import run_deadline as deadline
from run_deadline import claim, digest, encode, latency, need, read


def bind():
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["certificate_receipt_sha256"]
    need(digest(RECEIPT)==receipt_pin,"pinned certificate-deadline receipt")
    proof = read(RECEIPT)
    need(proof["status"]==proof["independent_audit"]["status"]=="PASS" and proof["byte_identical_replay"]
         and all(digest(OWNER.parent / p)==h for p,h in proof["files_sha256"].items()),"verified earlier sources")
    old,previous,context,immediate,_,frozen = deadline.bind()
    outcome = PARENT / "results/study.json"
    need(digest(outcome)==proof["study_sha256"] and digest(PARENT / "freeze.json")==proof["freeze_sha256"]
         and read(PARENT / "freeze.json")==frozen and plan["roles"]==old["attaining_policy_roles"],
         "same measured calendars, focal roles and fixed-delay capture")
    method = {"study":plan["study"],"certificate_receipt_sha256":receipt_pin,
              "previous_study_sha256":proof["study_sha256"],"files_sha256":{p:digest(HERE / p) for p in FILES}}
    return plan,previous,context,immediate,read(outcome),method


class WorldSet:
    def __init__(self,num_calendars,horizon,losses,slow):
        self.horizon = horizon
        self.full = (1 << horizon)-1
        masks = range(self.full+1)
        self.worlds = tuple((s,lost,late) for s in range(num_calendars) for lost in masks if lost.bit_count()<=losses
                            for late in masks if late.bit_count()<=slow)
        self.all = (1 << len(self.worlds))-1
        self.calendars = [0]*num_calendars
        self.lost = [0]*horizon
        self.late = [0]*horizon
        for i,(s,lost,late) in enumerate(self.worlds):
            bit = 1 << i
            self.calendars[s] |= bit
            for j in range(horizon):
                if lost & (1 << j):
                    self.lost[j] |= bit
                if late & (1 << j):
                    self.late[j] |= bit

    def terminal(self,ready,good):
        cohorts = defaultdict(int)
        for i,(s,lost,late) in enumerate(self.worlds):
            cohorts[(~late | ready[s]) & ~lost & self.full] |= 1 << i
        wins = tuple(sum(group for usable,group in cohorts.items() if good[mask & usable])
                     for mask in range(self.full+1))
        fixed = min((m.bit_count() for m,bits in enumerate(wins) if bits==self.all),default=None)
        return wins,fixed


class Observation:
    def __init__(self,worlds,clock):
        self.horizon,self.worlds,self.all = worlds.horizon,worlds.worlds,worlds.all
        bands = []
        for ordinal in range(self.horizon):
            row = []
            for j in range(ordinal):
                slow_due = sum(mask for mask,cal in zip(worlds.calendars,clock,strict=True) if cal[ordinal] & (1 << j))
                arrived = self.all & (~worlds.late[j] | slow_due)
                row.append((self.all ^ arrived,arrived & ~worlds.lost[j],arrived & worlds.lost[j]))
            bands.append(row)
        self.bands = bands
        self.split = cache(self.split)

    def split(self,i,attempted):
        if not attempted:
            return (self.all,)
        last = attempted.bit_length()-1
        return tuple(v for a in self.split(i,attempted ^ (1 << last)) for b in self.bands[i][last] if (v := a&b))


class Planner(deadline.DeadlinePlanner):
    def policy(self,ready):
        masks = []
        for i,(s,lost,late) in enumerate(self.obs.worlds):
            belief,attempted = self.obs.all,0
            for j in range(self.obs.horizon):
                belief &= next(g for g in self.obs.split(j,attempted) if g & (1 << i))
                _,action = self.cost(j,attempted,belief)
                if action=="stop":
                    break
                if action=="attempt":
                    attempted |= 1 << j
            masks.append([attempted,attempted & ~lost & (~late | ready[s])])
        return masks


def solve_row(obs, terminal, lag_ends, issue_lag, earlier, proof_delay):
    immediate,eventual_cap = earlier
    queries = {}

    def point(index):
        if index not in queries:
            wins,fixed,_ = terminal[index]
            if fixed is None or fixed==immediate:
                cost = fixed
            else:
                fit = Planner(obs,wins)
                cost = fit.minimum()
                fit.ready.cache_clear()
                fit.cost.cache_clear()
            need(cost is None or immediate<=cost<=fixed,"immediate-feedback and fixed-schedule comparators")
            queries[index] = cost
        return queries[index]

    eventual,by_eighth = point(0),point(issue_lag)
    need(eventual is not None and eventual<=eventual_cap and (by_eighth is None or by_eighth>=eventual),
         "eventual minimum and fixed all-slow bound")
    lo,hi = 0,len(lag_ends)
    while hi-lo>1:
        mid = (lo+hi)//2
        if point(mid)==eventual:
            lo = mid
        else:
            hi = mid
    threshold = lag_ends[lo]
    answer = {"eventual_attempts":eventual,"by_eighth_attempts":by_eighth,
              "eventual_fixed_attempts":terminal[0][1],"by_eighth_fixed_attempts":terminal[issue_lag][1],
              "max_remaining_delay_cycles":threshold}
    if proof_delay is not None:
        planner = Planner(obs,terminal[lo][0])
        need(planner.minimum()==eventual,"attaining sparse-delay policy")
        answer["witness"] = {"reference_delay_cycles":proof_delay,"terminal_index":lo,
                             "attempted_and_delivered_masks":planner.policy(terminal[lo][2])}
        planner.ready.cache_clear()
        planner.cost.cache_clear()
    return answer


def evaluate(plan,previous,context,immediate,old,marker):
    cycles = context[1]
    names = previous["matched_repeats"]
    calendars = tuple(cycles[name] for name in names)
    horizon = len(calendars[0])
    ends = old["remaining_delay_through_cycles"]
    lags = [*ends[:-1],ends[-2]+1]
    ready = [deadline.readiness(calendars,h) for h in lags]
    drift = [Q(old["drift_starts"][0]),Q(old["drift_starts"][-1])]
    branches = {}
    for (name,loss) in plan["roles"]:
        d = 0 if name=="zero" else len(old["drift_starts"])-1
        k = old["loss_budgets"].index(loss)
        good = tuple(q is None or drift[bool(d)]<Q(q) for q in immediate["joint_first_failing_drift"])
        need(all(not good[m] or good[m | (1 << i)] for m in range(1 << horizon) for i in range(horizon)),
             "monotone inherited certificate predicate")
        for slow in plan["slow_budgets"]:
            worlds = WorldSet(len(calendars),horizon,loss,slow)
            terminals = [(*worlds.terminal(mask,good),mask) for mask in ready]
            values = []
            for j,row in enumerate(old["latency_classes"]):
                bound = row["through_delay_cycles"]
                delay = old["latency_classes"][-2]["through_delay_cycles"]+1 if bound is None else bound
                obs = Observation(worlds,latency.availability(calendars,delay))
                i = bisect_left(lags,delay)
                ref = next((p for p in plan["witness_delays_cycles"]
                            if (j==0 or p>old["latency_classes"][j-1]["through_delay_cycles"])
                            and (bound is None or p<=bound)),None)
                former = row["attempts"][d][k]
                result = solve_row(obs,terminals,ends,i,(old["latency_classes"][0]["attempts"][d][k][0],former[0]),ref)
                need(former[i] is None or (result["by_eighth_attempts"] is not None
                                           and result["by_eighth_attempts"]<=former[i]),"fixed-late deadline comparison")
                if "witness" in result:
                    result["witness"]["minimum_wait_cycles"] = 0 if result["max_remaining_delay_cycles"] is None else max(
                        0,ref-result["max_remaining_delay_cycles"])
                values.append({"through_delay_cycles":bound,**result})
                obs.split.cache_clear()
            key = f"{name}:{loss}:{slow}"
            branches[key] = {"worlds":len(worlds.worlds),"classes":values}
            print(f"{key}: {len(values)} delay classes",file=sys.stderr,flush=True)
    return marker | {"calendar_order":names,"cycles":cycles,"remaining_delay_through_cycles":ends,"arms":branches}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,previous,context,immediate,old,method = bind()
    if args.action=="seal":
        need(not OUT.exists(),"fresh sparse-delay study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE)==args.freeze_sha256 and read(FREEZE)==method,"pinned sparse-delay method")
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256,"previous_study_sha256":method["previous_study_sha256"]}
    first,result = OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
        claim(result,evaluate(plan,previous,context,immediate,old,marker))
        print(digest(result))
        return
    need(read(first)==marker and digest(result)==args.study_sha256,"pinned first sparse-delay output")
    if args.action=="replay":
        need(result.read_bytes()==encode(evaluate(plan,previous,context,immediate,old,marker)),"byte-identical sparse-delay result")
        print(args.study_sha256)
    else:
        from audit_sparse_delay import audit
        checked = audit(plan,previous,context,immediate,old,read(result),marker)
        sys.stdout.buffer.write(encode(checked | {"study_sha256":args.study_sha256}))


if __name__=="__main__":
    main()
