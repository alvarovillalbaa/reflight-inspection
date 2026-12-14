# Simultaneous unresolved decisions under differential calibration bias

The [preceding study](../pod-shared-omissions-v1/README.md) shifts two
inspector signals in the same direction by the same amount and
reports maxima separately for clean and flawed sites. Keep its fixed
thresholds, vote rules and shared omission masks. Compare that same
offset model with two independent offsets, each inside the same
signed radius. Score all 80 sites under each one panel assignment.
[NASA/TM-20220013822, Appendix B](https://ntrs.nasa.gov/citations/20220013822)

For each affected channel, partition the allowed integer offsets into
intervals with identical votes. A signal at margin `d` from its site's
threshold changes vote at shift `1-d`. Two interval choices become
available at the larger of their two distances from zero. For the
common-offset model, the intervals must intersect and the distance is
from zero to their intersection. Sweep the least required radii and
carry every attainable score forward as the radius grows.

Omissions widen the possible vote tally at each site. Count unresolved
sites in each truth group. Both the total and the smaller of those two
counts require the same masks and actual offsets for all sites. A
separate maximum for each group can represent different panels; their
sum gives an upper bound on simultaneous workload.

Run `python3 -B run_differential.py replay --freeze-sha256 SHA --study-sha256 SHA`
with the two verification pins. The independent audit uses literal
signals at the nearest transitions and pads each site's packed vote
count to isolate carries.

The analysis reuses the simulated NASA example and the same two rules.
The calibration grid describes hypothetical shifts in printed signal
units. Field frequencies and physical inspection performance require
separate evidence.
