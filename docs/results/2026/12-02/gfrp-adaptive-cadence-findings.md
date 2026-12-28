# Causal capture reduces the worst-case number of attempts

With one potentially missing image and independent registration bow,
the best causal policy needs **five attempts** in the worst case
across the two archived 40 N·m GFRP repeats. The best predetermined
schedule needs **seven**. Given no loss, the respective optima use
four and six attempts and both stop at image ordinal seven. The
worst case can still require the eighth archive opportunity. Both
use the inherited certificate of ordered growth contrast strictly
above 10 mm² per 100,000 loading cycles.
[Published GFRP fatigue data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Bow drift allowance, equivalent mm per 100,000 cycles | No losses | Up to one loss | Up to two losses |
|---|---:|---:|---:|
| 0 | 3 / 3 | 4 / 5 | 6 / 7 |
| 2 | 3 / 3 | 5 / 6 | Infeasible |
| 4 | 3 / 3 | 5 / 6 | Infeasible |
| 5 | 3 / 3 | 5 / 7 | Infeasible |
| Independent bow | 3 / 3 | 5 / 7 | Infeasible |

Entries give adaptive / fixed worst-case attempt counts by the
eighth opportunity. With one loss, the exact full-horizon frontier
starts at 4 / 5. It changes to 4 / 6, 5 / 6 and 5 / 7 at about
1.543308317, 1.566578031 and 4.193142198, respectively. Breakpoint
equality uses the higher-drift decision.

The two-loss guarantee holds at drift strictly below the inherited
break of about **0.186144943 mm per 100,000 cycles**. At the exact
break, losing ordinals 1 and 2 in DEM_03 makes even the remaining
six frames insufficient. Any causal result on that loss pattern
uses a subset of those six. In the admissible drift range, the
adaptive worst case is six attempts and the fixed worst case is
seven. Both can finish by the seventh opportunity.

Across all 14 exact drift regimes and eight archive horizons,
the adaptive policy saves at least one worst-case attempt in
every feasible one-loss role (34) and both feasible two-loss
roles. It keeps the earliest feasible deadline in each regime.
For independent bow the no-loss adaptive branch attempts images
1, 3, 4 and 7. A missing image at ordinal 7 triggers a recovery
attempt at ordinal 8. This achieves the five-attempt worst case
without using damage readings to branch.
[Exact decisions and policy trees](../../../../successors/gfrp-adaptive-cadence-v1/results/study.json)

The audit rebuilt the joint rate thresholds, checked 432
horizon/loss/drift decisions including the display checkpoints,
and executed all 42 terminal histories of the 11 saved policy
trees. The capture replayed byte for byte in a read-only
two-owner export. These are retrospective capture guarantees
on the archived opportunities. Actual failure rates, image
delivery latency and transfer to new specimens remain open.
[Verification](gfrp-adaptive-cadence-verification.json) ·
[Registered method](../../../../successors/gfrp-adaptive-cadence-v1/README.md)
