# Inspection cadence for a quantified GFRP reversal

Use the observed GFRP checkpoint cycle counts and the
independent ±5 mm shift bounds from AE-05. At each retained
mask form consecutive contrast changes across the surviving
checkpoints. For the rate metric divide each change by its
actual elapsed cycles in units of 100,000 cycles. The cycle
counts are specimen-specific even when the ordinals coincide.
[Published dataset](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For a proposed maximum ordered margin r, there must be
a valley pivot p for a feasible history whose reversal
is at most r. Before p, every rate is at most r. Starting
at p, every rate is at least −r. An objectively forced
increase above r over any retained pair ending at e
excludes every p at or after e. A forced decrease starting
at s excludes every p at or before s. These incompatibilities
are sufficient because each branch can be filled by
propagating the lowest admissible value outward from p.

A pair of forced changes rules out every pivot when
e ≤ s + 1, where e and s are indices in the retained list.
The maximum of the smaller forced rate over such conflicts,
with a floor of zero, is the sharp minimum ordered rate
margin. The actual consecutive intervals attaining a
guarantee can differ with the admissible contrast history.
Apply the same relation with unit distances for amount.

For a positive target rate, subtract the target times the
appropriate elapsed cycles from each pair's contrast gap.
The same conflicts bound the largest common correction
that still guarantees that rate. Expanding each interval by
the AE-05 per-image allowance multiplies a millimeter of
bow by twice that allowance in each pair gap. Divide the
limiting gap by this factor to get an inclusive bow limit.

Enumerate every retained and planned mask with up to two
omissions, including endpoint losses. Adding observations
preserves or strengthens an ordered rate guarantee since
each coarser rate averages its constituent rates. Amount
can improve when an interval joins across a missing image,
so both metrics explicitly include every allowable loss count.
The independent auditor constructs valley histories by exact
outward propagation and tests an infinitesimal reduction of
the proposed margin. No producer implementation is imported.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_rate.py replay --freeze-sha256 <pin>
python3.12 -B audit_rate.py --freeze-sha256 <pin> --study-sha256 <pin>
```

The schedules describe these archived projected observations.
The comparison leaves prospective inspection timing,
camera calibration and fatigue mechanics open.
