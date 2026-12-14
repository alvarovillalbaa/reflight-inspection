"""Verify exact aggregate delay cuts and discrete causal worlds independently."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cache
from itertools import product

from audit_adaptive import onsets_for
from audit_sparse_delay import Feasibility
from run_sparse_delay import need


def check_profiles(calendars,good,loss,slow,records,counts):
    h = len(calendars[0])
    minima = [{} for _ in good]
    delay_ages = [[row[-1]-t+1 for t in row] for row in calendars]
    for states in product(range(4), repeat=h):
        state_masks = [sum(1 << j for j,s in enumerate(states) if s==k) for k in range(1,4)]
        due,dropped,late = state_masks
        n = late.bit_count()
        if good[due] or dropped.bit_count()>loss or (slow is not None and n>slow):
            continue
        tried = due|dropped|late
        cost = min(sum(age for j,age in enumerate(row) if late & (1 << j)) for row in delay_ages)
        minima[tried][n] = min(cost,minima[tried].get(n,cost))
        counts["failure_partitions_examined"] += 1
    for m,(independent,rows) in enumerate(zip(minima,records,strict=True)):
        filtered = []
        for n,b in sorted(independent.items()):
            if not filtered or b<filtered[-1][1]:
                filtered.append((n,b))
        need([(n,b) for n,b,*_ in rows]==filtered,"exact nondominated failure lines")
        for n,b,r,dropped,late in rows:
            need(0<=r<len(calendars) and dropped & late==0 and (dropped|late) & ~m==0
                 and dropped.bit_count()<=loss and late.bit_count()==n and (slow is None or n<=slow)
                 and not good[m & ~(dropped|late)]
                 and b==sum(age for j,age in enumerate(delay_ages[r]) if late & (1 << j)),
                 "literal failing image mask and integer delay cost")
            counts["fixed_failure_witnesses"] += 1
    counts["fixed_profiles_checked"] += len(records)


def test_at(lines,wait,budget):
    return all(base+n*wait>budget for n,base,*_ in lines)


def check_fixed(records,budget,wait,claim):
    valid = [m for m,lines in enumerate(records) if test_at(lines,wait,budget)]
    need(min((m.bit_count() for m in valid),default=None)==claim["minimum_attempts"],
         "exact best fixed count at registered wait")
    remaining = defaultdict(list)
    for m,lines in enumerate(records):
        if not any(n==0 and base<=budget for n,base,*_ in lines):
            remaining[m.bit_count()].append(m)
    by_count = claim["minimum_wait_by_exact_attempt_count"]
    need(set(by_count)==set(map(str,remaining)),"complete attainable attempt counts")
    for key,(w,m) in by_count.items():
        candidates = remaining[int(key)]
        need(w>=0 and m==min(c for c in candidates if test_at(records[c],w,budget))
             and (w==0 or all(not test_at(records[c],w-1,budget) for c in candidates)),
             "exact integer wait boundary and lexicographic witness")
    need(claim["all_eight_minimum_wait"]==(by_count[str((len(records)-1).bit_count())][0]
         if str((len(records)-1).bit_count()) in by_count else None),"same all-opportunities wait boundary")


def delivered_epoch_vectors(row,wait,budget,slow):
    deadline = row[-1]+wait
    options = []
    for j,t in enumerate(row):
        cuts = sorted({*row[j+1:],deadline})
        epochs = [t,*[c+1 for c in cuts]]
        options.append([value for value in epochs if value-t<=budget])

    def expand(i,left,count):
        if i==len(row):
            yield ()
            return
        for t in options[i]:
            delta = t-row[i]
            remaining = count-(delta>0)
            if delta<=left and remaining>=0:
                for tail in expand(i+1,left-delta,remaining):
                    yield (t,*tail)

    return expand(0,budget,len(row) if slow is None else slow)


class CausalCheck(Feasibility):
    def __init__(self,calendars,wait,budget,loss,slow,good):
        self.good = good
        self.horizon = h = len(calendars[0])
        self.full = (1 << h)-1
        self.arrivals = [[] for _ in range(h)]
        self.usable = []
        masks = [m for m in range(1 << h) if m.bit_count()<=loss]
        for row in calendars:
            for epochs in delivered_epoch_vectors(row,wait,budget,slow):
                last = sum(1 << j for j,end in enumerate(epochs) if end<=row[-1]+wait)
                seen = [sum(1 << j for j,end in enumerate(epochs[:i]) if end<=t) for i,t in enumerate(row)]
                for gone in masks:
                    self.usable.append(last & ~gone)
                    for j,arrived in enumerate(seen):
                        self.arrivals[j].append((arrived,gone & arrived))
        self.all = (1 << len(self.usable))-1
        self.groups = []
        for most in self.arrivals:
            groups = defaultdict(int)
            for i,key in enumerate(most):
                groups[key] |= 1 << i
            self.groups.append(groups)
        self.split = cache(self.split)

    def terminal(self,lag):
        need(lag==0,"literal deadline fixed in audit")
        return self.usable

    def split(self,i,attempts):
        parts = defaultdict(int)
        for (arrived,gone),bits in self.groups[i].items():
            parts[arrived & attempts,gone & attempts] |= bits
        return tuple(parts.values())


def audit(plan,previous,context,immediate,deadline,result,marker):
    _,cycles,raw,continuous,allowance = context
    names = previous["matched_repeats"]
    calendars = tuple(cycles[name] for name in names)
    source = onsets_for(cycles,raw,continuous,allowance,Q(previous["strict_target_mm2_per_100000_cycles"]))
    joint = [min((v[i] for v in source.values() if v[i] is not None),default=None) for i in range(1 << len(calendars[0]))]
    need(joint==[None if v is None else Q(v) for v in immediate["joint_first_failing_drift"]]
         and all(result[k]==v for k,v in marker.items())
         and result["cycles"]==cycles and result["calendar_order"]==names,"literal independent cross-owner criterion and calendars")
    counts = Counter()
    need(set(result["roles"])=={f"{n}:{l}" for n,l in plan["roles"]},"complete registered role list")
    for name,loss in plan["roles"]:
        d = 0 if name=="zero" else len(deadline["drift_starts"])-1
        good = tuple(q is None or Q(deadline["drift_starts"][d])<q for q in joint)
        baseline = deadline["latency_classes"][0]["attempts"][d][deadline["loss_budgets"].index(loss)][0]
        instant = CausalCheck(calendars,0,0,loss,None,good)
        need(instant.win(0)(baseline) and not instant.win(0)(baseline-1),"independent immediate-feedback optimum")
        instant.split.cache_clear()
        role = f"{name}:{loss}"
        arms = result["roles"][role]
        keys = ["unbounded" if n is None else str(n) for n in plan["slow_limits"]]
        need(set(arms)==set(keys),"complete slow-delay limits")
        for slow,key in zip(plan["slow_limits"],keys,strict=True):
            arm = arms[key]
            rows = arm["failure_lines_by_attempt_mask"]
            check_profiles(calendars,good,loss,slow,rows,counts)
            roster = product(plan["aggregate_budgets_cycles"],plan["deadline_wait_cycles"])
            for (budget,wait),q in zip(roster,arm["scenarios"],strict=True):
                case = {"role":role,"slow_limit":slow,"budget_cycles":budget,"wait_cycles":wait}
                need(all(q[k]==v for k,v in case.items()),"same complete query roster")
                check_fixed(rows,budget,wait,q["fixed"])
                fixed = q["fixed"]["minimum_attempts"]
                label = q["adaptive"]["method"]
                k = q["adaptive"]["attempts"]
                retained = case==plan["policy_witness"] and k is not None
                need(("policy" in q["adaptive"])==retained,"registered causal witness status")
                if label=="all_attempts_fail":
                    need(k is None and fixed is None and not test_at(rows[-1],wait,budget),
                         "all-attempt failure excludes every causal schedule")
                elif label=="matched_immediate_lower_bound":
                    need(k==fixed==baseline,"matching lower and upper certificates")
                else:
                    need(label=="causal_minimax","registered minimax branch")
                    model = CausalCheck(calendars,wait,budget,loss,slow,good)
                    need(len(model.usable)==q["adaptive"]["clock_worlds"],"same complete finite scenario world count")
                    win = model.win(0)
                    need((k is None and not win(model.horizon)) or (type(k) is int and baseline<=k<=fixed
                          and win(k) and not win(k-1)),"independent exact aggregate-delay causal count")
                    if retained:
                        model.inspect_policy(q["adaptive"]["policy"],0,k)
                        counts["witness_worlds_checked"] += len(model.usable)
                    model.split.cache_clear()
                    counts["explicit_causal_queries"] += 1
                    counts["clock_worlds_checked"] += len(model.usable)
                counts["budget_deadline_queries"] += 1
    return {"status":"PASS",**counts}
