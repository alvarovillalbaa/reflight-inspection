# GFRP image cadence with a bounded drift in camera bow

For the same [three archived GFRP fatigue histories](https://data.mendeley.com/datasets/vbs8kbv9wt/2),
vary equivalent axial bow inside ±4 mm, with an optional bound
on its change per 100,000 actual cycles. Keep the inherited
independent ±5 mm transverse shift and all 256 retained masks
per specimen. AE-05 supplies pinned contrast intervals and
full-history controls as JSON. AE-07 computes the subset and
omission results using its own code.

Fix a proposed rate and a valley pivot. On each outward path
from the pivot, the corrected contrast can decrease by at most
the rate times elapsed cycles. With a pre-bow interval
`[L_i,U_i]` and signed projected bow contribution `b_i`, every
ordered pair on the path must satisfy
`b_j-b_i >= L_i-U_j-rate*(t_j-t_i)_abs`. These projected
inequalities suffice. Given feasible bow contributions, sweep
outward from the pivot and keep the larger of each lower
endpoint and the previous value minus the rate allowance.
The pair inequalities ensure the upper endpoints are respected.

The projected system embeds the bow range as all ordered
pairwise differences of at least −270 mm². A common translation
then places every contribution within ±135 mm². For drifting
bow impose both directions on successive retained times.
Linear interpolation and constant extrapolation of the bow
extend a retained path to every omitted checkpoint. The extra
pre-bow contrasts can be chosen independently.

At each mask, test the full-history analytic form from AE-05
using the subset's own zero-drift rate, independent rate and
exact crossover. If one pivot works at both endpoints, the
pointwise bound and interpolation certify the continuous curve.
Where that construction fails, solve the registered fixed-drift
and inverse-target problems directly with rational difference
constraints. The independent audit uses the unprojected
graph and verifies exact feasibility and exclusion immediately
below every computed nonzero minimum in those cases.

Shared schedules maximize the worst surviving rate across
the two 40 N·m repeats and up to the registered number of
omissions. For each target the inverse frontier records the
earliest drift at which a surviving history can have a rate
at or below it. A positive finite threshold therefore
guarantees a **strictly** greater rate only for drift below
that threshold. A null threshold means the strict target is
guaranteed even for independent bow. Results are retrospective
on the archived ordinals and concern projected spatial
contrast. Actual camera error, timing between images,
transfer and maintenance authority remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_cadence.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_cadence.py --freeze-sha256 <pin> --study-sha256 <pin>
```
