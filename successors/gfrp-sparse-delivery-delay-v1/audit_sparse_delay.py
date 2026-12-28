"""Verify sparse-delay budgets with literal receipt clocks and Boolean feasibility."""

from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import cache
from itertools import product

from audit_adaptive import onsets_for
from run_sparse_delay import need


class Feasibility:
    def __init__(self,calendars,worlds,delay,good):
        self.cycles,self.worlds,self.delay = calendars,worlds,delay
        self.horizon = len(calendars[0])
        self.full,self.all = (1 << self.horizon)-1,(1 << len(worlds))-1
        self.good = good
        self.split = cache(self.split)
        self.arrivals = []
        for i in range(self.horizon):
            arrived = []
            for s,lost,slow in worlds:
                row = calendars[s]
                ready = sum(1 << j for j in range(i) if row[j]+(delay if slow & (1 << j) else 0)<=row[i])
                arrived.append((ready,lost & ready))
            self.arrivals.append(arrived)

    def split(self,i,attempts):
        groups = defaultdict(int)
        for j,(returned,lost) in enumerate(self.arrivals[i]):
            groups[returned&attempts,lost&attempts] |= 1 << j
        return tuple(groups.values())

    def terminal(self,lag):
        usable = []
        for s,lost,slow in self.worlds:
            row = self.cycles[s]
            mask = sum(1 << j for j,t in enumerate(row) if not lost & (1 << j)
                       and (not slow & (1 << j) or t+lag<=row[-1]))
            usable.append(mask)
        return usable

    def verify_optimum(self,lag,value,fixed,lower):
        eligible = set(self.terminal(lag))
        ordered = sorted(range(self.full+1),key=int.bit_count)
        best_fixed = next((tried.bit_count() for tried in ordered if all(self.good[tried&m] for m in eligible)),None)
        need(best_fixed==fixed,"independent fixed-schedule minimum")
        if fixed is None:
            need(value is None and not all(self.good[m] for m in eligible),"all eight opportunities cannot certify")
            return
        need(type(value) is int and lower<=value<=fixed,"valid reported adaptive budget")
        available = self.win(lag)
        need(available(value) and (value==lower or not available(value-1)),"independent exact minimax count")

    def win(self,lag):
        terminal = self.terminal(lag)
        cohorts = defaultdict(int)
        for j,ready in enumerate(terminal):
            cohorts[ready] |= 1 << j

        @cache
        def won(tried):
            return sum(bits for ready,bits in cohorts.items() if self.good[ready&tried])

        @cache
        def feasible(i,tried,possible,left):
            if not possible & ~won(tried):
                return True
            if not left or i==self.horizon:
                return False
            for group in self.split(i,tried):
                known = possible & group
                if known and not (feasible(i+1,tried,known,left)
                                  or feasible(i+1,tried | (1 << i),known,left-1)):
                    return False
            return True

        def check(budget):
            result = feasible(0,0,self.all,budget)
            feasible.cache_clear()
            return result
        return check

    def inspect_policy(self,rows,lag,expected):
        ready = self.terminal(lag)
        worst = 0
        actions = {}
        for index,((tried,delivered),usable) in enumerate(zip(rows,ready,strict=True)):
            need(0<=tried<=self.full and delivered==tried&usable and self.good[delivered],
                 "literal scenario meets the certificate deadline")
            flags = []
            prior = 0
            for i in range(self.horizon):
                available,lost = self.arrivals[i][index]
                flags.append((available&prior,lost&prior))
                key = i,prior,tuple(flags)
                attempt = tried & (1 << i)
                need(actions.setdefault(key,attempt)==attempt,"indistinguishable scenarios have causal actions")
                prior |= attempt
            worst = max(worst,tried.bit_count())
        need(worst==expected,"causal witness attains the exact worst-case budget")


def audit(plan,previous,context,immediate,old,result,marker):
    _,cycles,raw,continuous,allowance = context
    names = previous["matched_repeats"]
    calendars = tuple(cycles[name] for name in names)
    h = len(calendars[0])
    masks = range(1 << h)
    source = onsets_for(cycles,raw,continuous,allowance,Q(previous["strict_target_mm2_per_100000_cycles"]))
    joint = [min((v[i] for v in source.values() if v[i] is not None),default=None) for i in masks]
    drift = list(map(Q,old["drift_starts"]))
    need(joint==[None if v is None else Q(v) for v in immediate["joint_first_failing_drift"]]
         and drift==sorted({q for q in joint if q is not None}),"literal AE-05 and AE-07 certificate thresholds")
    ends = sorted({row[-1]-t for row in calendars for t in row})
    lags = [*ends,ends[-1]+1]
    cuts = sorted({t-u for row in calendars for i,t in enumerate(row) for u in row[:i]})
    need(all(result[k]==v for k,v in marker.items()) and result["cycles"]==cycles and result["calendar_order"]==names
         and result["remaining_delay_through_cycles"]==old["remaining_delay_through_cycles"]==[*ends,None]
         and set(result["arms"])=={f"{n}:{l}:{s}" for n,l in plan["roles"] for s in plan["slow_budgets"]},
         "both observed calendars and all registered budgets")
    counts = Counter()
    for (name,loss),slow_budget in product(plan["roles"],plan["slow_budgets"]):
        arm = result["arms"][f"{name}:{loss}:{slow_budget}"]
        world_rows = tuple((s,lost,late) for s,lost,late in product(range(len(calendars)),masks,masks)
                           if lost.bit_count()<=loss and late.bit_count()<=slow_budget)
        d = 0 if name=="zero" else len(drift)-1
        k = old["loss_budgets"].index(loss)
        good = tuple(q is None or drift[d]<q for q in joint)
        need(arm["worlds"]==len(world_rows)
             and all(not good[m] or good[m | (1 << i)] for m in masks for i in range(h)),
             "budget roster and monotone evidence")
        named = set()
        immediate_budget = old["latency_classes"][0]["attempts"][d][k][0]
        for j,(through,record,former) in enumerate(zip([*cuts,None],arm["classes"],old["latency_classes"],strict=True)):
            delay = through if through is not None else cuts[-1]+1
            need(record["through_delay_cycles"]==through==former["through_delay_cycles"],"complete acquisition clock")
            model = Feasibility(calendars,world_rows,delay,good)
            value = record["eventual_attempts"]
            deadline_value = record["by_eighth_attempts"]
            model.verify_optimum(0,value,record["eventual_fixed_attempts"],immediate_budget)
            model.verify_optimum(delay,deadline_value,record["by_eighth_fixed_attempts"],value)
            former_counts = former["attempts"][d][k]
            i = bisect_left(lags,delay)
            need(value<=former_counts[0] and (former_counts[i] is None or deadline_value<=former_counts[i]),
                 "known all-slow guarantees transfer")
            boundary = record["max_remaining_delay_cycles"]
            t = len(ends) if boundary is None else ends.index(boundary)
            need(model.win(lags[t])(value) and (t==len(ends) or not model.win(lags[t+1])(value)),
                 "exact earliest certificate deadline at the eventual minimum")
            references = [p for p in plan["witness_delays_cycles"] if (j==0 or p>cuts[j-1])
                          and (through is None or p<=through)]
            need(len(references)<=1 and bool(references)==("witness" in record),"complete reference witness roster")
            if references:
                p = references[0]
                witness = record["witness"]
                wait = 0 if boundary is None else max(0,p-boundary)
                need(witness["reference_delay_cycles"]==p and witness["terminal_index"]==t
                     and witness["minimum_wait_cycles"]==wait,"same exact nonnegative waiting time")
                exact = Feasibility(calendars,world_rows,p,good)
                need(p-wait<=lags[t],"the saved evidence is due by the physical deadline")
                exact.inspect_policy(witness["attempted_and_delivered_masks"],lags[t],value)
                named.add(p)
                counts["witness_worlds_verified"] += len(world_rows)
                counts["policies_verified"] += 1
            model.split.cache_clear()
            counts["clock_roles_verified"] += 1
        need(named==set(plan["witness_delays_cycles"]),"every registered reference delay retained")
    return {"status":"PASS",**counts}
