# Retaining a quantified GFRP reversal when an image is lost

At 4 mm of equivalent axial bow and independent ±5 mm
transverse shifts, **seven planned images** are the minimum
needed to guarantee an ordered growth-contrast rate of at
least 10 mm² per 100,000 cycles in both 40 N·m repeats when
any one image may be missing. The best six-image guarantee
is about **6.664 mm² per 100,000 cycles**. Seven raise it
to **11.580 mm² per 100,000 cycles**. Eight give the same
guarantee. These numbers bound each of the two ordered
directions, outer-dominant growth followed by center-dominant
growth. For each rate, divide the contrast change by the
actual elapsed cycles between surviving images.
[AE-05 whole histories](../../../../../propulsion-durability/docs/results/2026/11-27/crack-front-reversal-strength-findings.md)

| Planned count | Best shared ordinals with up to one loss | Sharp rate floor at 4 mm | Largest admissible bow at a rate of at least 10 (mm) | One limiting omission for the rate at 4 mm |
| ---: | --- | ---: | ---: | --- |
| 6 | 1, 2, 4, 5, 7, 8 | 6.664 | 3.762576 | 4 in DEM_03 |
| 7 | 1, 2, 3, 4, 5, 7, 8 | 11.580 | 4.099274 | 1 in DEM_03 |
| 8 | 1–8 | 11.580 | 4.099274 | 1 in DEM_03 |

Rate floors are in mm² per 100,000 cycles. The numbers shown
are rounded from exact rational results. At a target of 20,
the largest admissible bow with one loss falls to about
3.420944 mm even with all eight images planned. With two
losses the full eight-image schedule can lose the entire
positive rate guarantee at 4 mm. Without omissions, three
images already reach 20.912 by the seventh recorded ordinal.
With one omission the first positive common guarantee needs
the eighth ordinal across the available archived schedules.
These are retrospective schedules evaluated by ordinal on the
two original histories.
[Earlier sign-only study](gfrp-reversal-cadence-findings.md)

Amount and rate give different results when an image is
removed. In one DEM_03 subset, deleting ordinal 3 joins
intervals and raises the amount floor from 56.371 to
112.742 mm². The rate floor remains 24.246 mm² per
100,000 cycles. Across the complete mask comparison,
removing one image increased the amount floor on 103
DEM_03 and 113 DEM_04 transitions. None increases the
rate floor. The amount result concerns aggregation across
longer observed intervals.

The study reads six pinned producer files from
`propulsion-durability` and uses the earlier AE-07 sign
study as a parity check. It retains all 256 masks for each
of the three specimens. The independent audit verifies the
sharp amount and rate bounds, the positive-rate bow limits
and the optimal schedules across allowed omissions. The
50 N·m comparator has a zero margin at 4 mm for every mask.
[Method](../../../../successors/gfrp-rate-cadence-v1/README.md) ·
[Exact results](../../../../successors/gfrp-rate-cadence-v1/results/study.json) ·
[Verification](gfrp-rate-cadence-verification.json)

The rate describes a projected spatial growth contrast in
the archived specimens. Local crack speed, calibrated image
error and a prospective inspection rule remain open.
[Carreras et al. benchmark, CC BY 4.0](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
