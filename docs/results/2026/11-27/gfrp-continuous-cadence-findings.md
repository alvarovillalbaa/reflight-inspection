# Seven archived images match eight across the full camera-drift range

With up to one missing image, a single seven-image plan
matches the eight-image guarantee for **every** nonnegative
bow drift in the two 40 N·m GFRP repeats. It uses positions
**1, 2, 3, 4, 5, 7 and 8** and is the only seven-image
plan with this property across the whole modeled range.
The best six-image plan also matches eight through **4.137831479 mm per 100,000
cycles** of equivalent drift. At the exact boundary the
rates agree. At every larger drift, seven give a strictly
higher guarantee than six. These comparisons retain the
±4 mm absolute bow cap and independent ±5 mm transverse shifts.
[Published fatigue benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Exact continuous curves](../../../../successors/gfrp-drift-cadence-v1/continuous-v1/results/study.json)

| Equivalent drift in mm per 100,000 cycles | Best six-image rate | Best seven-image and eight-image rate |
| --- | ---: | ---: |
| 2 | 20.912 | 20.912 |
| 4 | 16.519 | 16.519 |
| 5 | 6.664 | 11.867 |
| Independent bow | 6.664 | 11.580 |

Rates are in mm² per 100,000 cycles. The six-image schedule
that matches eight through the stated limit uses archived
ordinals 1, 2, 3, 4, 6 and 7.
When the drift exceeds about 4.291996, 1, 2, 4, 5, 6 and 7
attain the constant 6.664 rate. After about 8.780101 the
earliest attaining set becomes 1, 2, 4, 5, 7 and 8. The
optimal value remains constant across that last change.

All 38 previously open retained masks have four exact
pieces, with slopes −33.75, 0, −33.75 and 0 in rate units
per unit of allowed drift. For example, images 1, 4 and 6
of DEM_04 hold a guarantee of 20.912 from about 1.720430
through 8.084498 mm per 100,000 cycles before the second
decline. The independent-bow rate for that mask is zero.
The exact curves reproduce every registered point rate and
inverse threshold from the prior study.
[Prior point and inverse study](gfrp-drift-cadence-findings.md)

The result covers all 768 retained masks, 768 planned-mask
curves across the three loss budgets, and 132 optimal
curves by issue and planned count. The proof applies to
the projected outer-to-center growth contrast on the
archived specimens. Actual camera drift and prospective
performance on new structures remain unmeasured.
[Method](../../../../successors/gfrp-drift-cadence-v1/continuous-v1/README.md) ·
[Verification](gfrp-continuous-cadence-verification.json)
