# Slower camera bow drift reduces the archived image requirement

With ±4 mm of equivalent axial bow and independent ±5 mm
transverse shifts, the two 40 N·m GFRP repeats need **five
planned images** to guarantee a rate above 10 mm² per
100,000 cycles after any one omission when the bow is common.
They need **six** at a drift limit of 2 mm per 100,000 cycles
and **seven** when bow can vary independently by image.
Both specimens retain their actual elapsed cycle counts.
[Measured GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[AE-05 producer evidence](../../../../../propulsion-durability/docs/results/2026/11-27/crack-front-bow-drift-findings.md)

| Bow drift limit in mm per 100,000 cycles | Best five-image rate | Best six-image rate | Best seven-image rate |
| --- | ---: | ---: | ---: |
| 0, common bow | 62.087 | 80.905 | 80.905 |
| 1 | 28.337 | 47.155 | 47.155 |
| 2 | 0 | 20.912 | 20.912 |
| 4 | 0 | 16.519 | 16.519 |
| 8 | 0 | 6.664 | 11.580 |
| Independent bow | 0 | 6.664 | 11.580 |

Rates are in mm² per 100,000 cycles. At a drift limit of 2,
the six-image plan uses archived ordinals **1, 2, 3, 4, 6, 7**.
Its first drift admitting a rate of 20 or less is about
**3.896846**. The best five-image plan keeps a rate strictly
above 10 for drift below **1.543308**, and the best six-image
plan does so below **4.193142**. The seven-image plan
stays strictly above 10 even with independent bow.

Tolerating two omissions requires much smaller drift. The
seven- and eight-image optima both guarantee a positive
rate for drift below about **0.482441** and a rate above 10
for drift below **0.186145**. At the exact boundary a
surviving history can reach the target or less.
[Exact schedule and inverse frontiers](../../../../successors/gfrp-drift-cadence-v1/results/study.json)

The full-history two-piece formula extends to **730 of
768** retained masks. Direct point and inverse solves
disprove that formula for the other 38. For example, with
only images 1, 4 and 6 of DEM_04 and a drift limit of 4,
the guarantee is about 20.912. Substituting the two
endpoint rates of that mask into the full-history formula
would give zero. The 38 cases have exact fixed-drift and
inverse results. Their full continuous rate curves remain
open. The 50 N·m comparator has zero guaranteed rate
across every retained mask under the independent transverse
shift arm.

These are retrospective ordinal combinations on two
repeats. The rate concerns an ordered reversal of projected
growth contrast, in which outer growth dominates before
center growth dominates. Actual camera drift and performance
on new structures remain unverified.
[Method](../../../../successors/gfrp-drift-cadence-v1/README.md) ·
[Verification](gfrp-drift-cadence-verification.json)
