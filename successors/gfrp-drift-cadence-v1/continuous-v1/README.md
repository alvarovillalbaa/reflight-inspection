# A continuous image-cadence frontier for the archived GFRP histories

The [parent study](../README.md) established the continuous
rate formula for 730 retained masks. Its exact point and
inverse results disproved that formula on 38 masks. Retain
their identity and compute all the missing continuous curves
from the same eight checkpoints per specimen. Reuse the
pinned AE-05 artifact exchange and the parent projected bow
constraints. Bow remains bounded by ±4 mm and transverse
shifts remain independently bounded by ±5 mm.

For one valley pivot, the projected inequalities form a
directed difference graph. A simple circuit with positive
rate coefficient gives an affine lower bound in the drift
limit. All circuits with zero rate coefficient contain only
nonpositive bow or drift edges. The sharp pivot rate is
therefore a continuous convex maximum of finitely many
affine bounds and zero. Evaluate two endpoint supports and
their exact intersection whenever neither support attains
both endpoints. A support that attains both endpoints
proves the entire intervening line. Take the lower envelope
of the eight or fewer pivots in each retained mask.

For each schedule, take the lower envelope over both 40 N·m
repeats and all allowable missing subsets. Take the upper
envelope of the eligible plans for every issue ordinal,
planned count and omission budget. Each piece names a
limiting retained mask or an attaining plan. Tied adjacent
records at a knot can each serve as a witness. The exact
piece boundaries and lines use rational arithmetic. Above
the saturation drift of eight equivalent millimetres divided
by the shortest adjacent interval in the archive, any two
bow contributions inside the box meet every drift constraint.
The independent-bow rate is the constant tail.

The independent audit verifies each convex pivot line at
both endpoints and an interior point using the unprojected
system. Equality at the interior with the chord forces
equality on the whole segment. It then checks each minimum
and maximum against its inputs over their common partition
and verifies attainer equality. Check every previously
reported point and inverse limit.

The [published GFRP data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
supply all observations used here. The frontiers describe
projected contrast on two retrospective repeats and a
50 N·m control. Actual camera drift, prospective schedules
and transfer to propulsion hardware remain unmeasured.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_continuous.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_continuous.py --freeze-sha256 <pin> --study-sha256 <pin>
```
