"""Invert GFRP evidence deadlines under a shared integer delay budget."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-sparse-delivery-delay-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-sparse-delivery-delay-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json","README.md","run_aggregate.py","audit_aggregate.py","tests/test_aggregate.py")

sys.path.insert(0,str(PARENT))
import run_sparse_delay as sparse
from run_sparse_delay import claim, digest, encode, need, read


def bind():
    plan = read(HERE/"protocol.json")
    pin = plan["sparse_receipt_sha256"]
    need(digest(RECEIPT)==pin,"pinned sparse-delay receipt")
    receipt = read(RECEIPT)
    need(receipt["status"]==receipt["independent_audit"]["status"]=="PASS" and receipt["byte_identical_replay"]
         and all(digest(OWNER.parent/p)==h for p,h in receipt["files_sha256"].items()),"verified cross-owner inputs")
    old,previous,context,immediate,deadline,method = sparse.bind()
    study = PARENT/"results/study.json"
    need(digest(study)==receipt["study_sha256"] and digest(PARENT/"freeze.json")==receipt["freeze_sha256"]
         and read(PARENT/"freeze.json")==method and old["roles"]==plan["roles"],"same frozen criteria and calendars")
    freeze = {"study":plan["study"],"sparse_receipt_sha256":pin,
              "files_sha256":{p:digest(HERE/p) for p in FILES}}
    return plan,previous,context,immediate,deadline,read(study),freeze


def maximal_failures(good):
    full = len(good)-1
    return [m for m in range(full+1) if not good[m]
            and all(good[m | (1 << j)] for j in range(full.bit_length()) if not m & (1 << j))]


def profiles(calendars,good,losses,slow):
    full = len(good)-1
    bad = maximal_failures(good)
    rows = []
    for tried in range(full+1):
        by_slope = {}
        for allowed in bad:
            missing = [1 << j for j in range(full.bit_length()) if tried & ~allowed & (1 << j)]
            dropped,delayed = sum(missing[:losses]),sum(missing[losses:])
            number = delayed.bit_count()
            if slow is not None and number > slow:
                continue
            for r,clock in enumerate(calendars):
                cost = sum(clock[-1]-t+1 for j,t in enumerate(clock) if delayed & (1 << j))
                choice = (number,cost,r,dropped,delayed)
                by_slope[number] = min(choice,by_slope.get(number,choice))
        keep = []
        for line in sorted(by_slope.values()):
            if not keep or line[1] < keep[-1][1]:
                keep.append(line)
        rows.append(keep)
    return rows


def least_wait(lines,budget):
    need(budget>=0,"nonnegative aggregate budget")
    if any(n==0 and base<=budget for n,base,*_ in lines):
        return None
    return max(0,*(max(0,(budget-base)//n+1) for n,base,*_ in lines if n)) if lines else 0


def fixed_summary(rows,budget,wait):
    by_count = {}
    for tried,lines in enumerate(rows):
        t = least_wait(lines,budget)
        if t is not None:
            choice = (t,tried)
            n = tried.bit_count()
            by_count[n] = min(choice,by_count.get(n,choice))
    enough = [n for n,(w,_) in by_count.items() if w<=wait]
    return {"minimum_attempts":min(enough,default=None),
            "minimum_wait_by_exact_attempt_count":{str(n):[w,m] for n,(w,m) in by_count.items()},
            "all_eight_minimum_wait":least_wait(rows[-1],budget)}


def delays_for(clock,wait,budget,slow):
    end = clock[-1]+wait
    choices = [tuple(sorted({0,end-t+1,*(v-t+1 for v in clock[j+1:])}))
               for j,t in enumerate(clock)]

    def vectors(j,left,count):
        if j==len(clock):
            yield ()
            return
        for d in choices[j]:
            if d<=left and (not d or count):
                for tail in vectors(j+1,left-d,count-(d>0)):
                    yield (d,*tail)

    return vectors(0,budget,len(clock) if slow is None else slow)


class Observation(sparse.Observation):
    def __init__(self,calendars,wait,budget,losses,slow):
        self.horizon = h = len(calendars[0])
        masks = tuple(m for m in range(1 << h) if m.bit_count()<=losses)
        self.worlds = tuple((r,lost,delays) for r,row in enumerate(calendars)
                            for delays in delays_for(row,wait,budget,slow) for lost in masks)
        self.all = (1 << len(self.worlds))-1
        self.usable = []
        # Build masks from bytearrays to avoid growing a large integer per flag.
        nbytes = (len(self.worlds)+7)//8
        raw = [[tuple(bytearray(nbytes) for _ in range(3)) for _ in range(i)] for i in range(h)]
        for k,(r,lost,delays) in enumerate(self.worlds):
            row = calendars[r]
            returned = tuple(t+d for t,d in zip(row,delays,strict=True))
            self.usable.append(sum(1 << j for j,t in enumerate(returned) if t<=row[-1]+wait and not lost & (1 << j)))
            for i,bands in enumerate(raw):
                for j,flags in enumerate(bands):
                    state = 0 if returned[j]>row[i] else 2 if lost & (1 << j) else 1
                    flags[state][k//8] |= 1 << (k%8)
        self.bands = [[tuple(int.from_bytes(flag,"little") for flag in flags) for flags in row] for row in raw]
        self.split = cache(self.split)

    def winning(self,good):
        cohorts = defaultdict(int)
        for i,mask in enumerate(self.usable):
            cohorts[mask] |= 1 << i
        return tuple(sum(bits for mask,bits in cohorts.items() if good[mask&m])
                     for m in range(1 << self.horizon))


def adaptive(calendars,good,losses,slow,budget,wait,immediate,fixed,save):
    if not save and (fixed is None or fixed==immediate):
        return {"attempts":fixed,"method":"all_attempts_fail" if fixed is None else "matched_immediate_lower_bound"}
    obs = Observation(calendars,wait,budget,losses,slow)
    planner = sparse.deadline.DeadlinePlanner(obs,obs.winning(good))
    count = planner.minimum()
    need((count is None and fixed is None) or (count is not None and immediate<=count<=fixed),
         "causal count between the immediate lower and fixed upper bounds")
    result = {"attempts":count,"method":"causal_minimax","clock_worlds":len(obs.worlds)}
    if save and count is not None:
        masks = []
        for i,usable in enumerate(obs.usable):
            attempted,belief = 0,obs.all
            for j in range(obs.horizon):
                belief &= next(group for group in obs.split(j,attempted) if group & (1 << i))
                _,action = planner.cost(j,attempted,belief)
                if action=="stop":
                    break
                if action=="attempt":
                    attempted |= 1 << j
            masks.append([attempted,attempted & usable])
        result["policy"] = masks
    planner.ready.cache_clear()
    planner.cost.cache_clear()
    obs.split.cache_clear()
    return result


def evaluate(plan,previous,context,immediate,deadline,old,marker):
    names = previous["matched_repeats"]
    cycles = context[1]
    calendars = tuple(cycles[name] for name in names)
    need(old["calendar_order"]==names and old["cycles"]==cycles,"same two measured repeat calendars")
    outputs = {}
    onsets = immediate["joint_first_failing_drift"]
    for name,loss in plan["roles"]:
        d = 0 if name=="zero" else len(deadline["drift_starts"])-1
        drift = Q(deadline["drift_starts"][d])
        good = tuple(q is None or drift<Q(q) for q in onsets)
        need(all(not good[m] or good[m | (1 << j)] for m in range(len(good)) for j in range(len(calendars[0]))),
             "monotone inherited evidence criterion")
        role = f"{name}:{loss}"
        lower = deadline["latency_classes"][0]["attempts"][d][deadline["loss_budgets"].index(loss)][0]
        rows = outputs[role] = {}
        for slow in plan["slow_limits"]:
            curves = profiles(calendars,good,loss,slow)
            queries = []
            for b in plan["aggregate_budgets_cycles"]:
                for w in plan["deadline_wait_cycles"]:
                    fixed = fixed_summary(curves,b,w)
                    key = {"role":role,"slow_limit":slow,"budget_cycles":b,"wait_cycles":w}
                    answer = adaptive(calendars,good,loss,slow,b,w,lower,fixed["minimum_attempts"],key==plan["policy_witness"])
                    queries.append(key | {"fixed":fixed,"adaptive":answer})
            rows["unbounded" if slow is None else str(slow)] = {"failure_lines_by_attempt_mask":curves,"scenarios":queries}
        print(f"Finished {role}",file=sys.stderr,flush=True)
    return marker | {"calendar_order":names,"cycles":cycles,"roles":outputs}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,previous,context,immediate,deadline,old,freeze = bind()
    if args.action=="seal":
        need(not OUT.exists(),"fresh aggregate-delay study")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE)==args.freeze_sha256 and read(FREEZE)==freeze,"pinned aggregate-delay method")
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
    else:
        need(read(first)==marker and digest(study)==args.study_sha256,"pinned aggregate-delay first capture")
    if args.action=="audit":
        from audit_aggregate import audit
        checked = audit(plan,previous,context,immediate,deadline,read(study),marker)
        sys.stdout.buffer.write(encode(checked | {"study_sha256":args.study_sha256}))
        return
    result = evaluate(plan,previous,context,immediate,deadline,old,marker)
    if args.action=="capture":
        claim(study,result)
    else:
        need(study.read_bytes()==encode(result),"byte-identical aggregate-delay result")
    print(digest(study))


if __name__=="__main__":
    main()
