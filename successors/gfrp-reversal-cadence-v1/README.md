# How many archived images preserve a GFRP growth reversal?

Consume three exact files from the AE-05 producer: its owner receipt,
freeze and study result. The immutable interface is the per-image
uncorrected contrast interval in the independent ±5 mm shift arm.
No producer package or source images are required. Original cycle
counts stay with each specimen. The two 40 N·m repeats share
ordinals for transfer and have distinct measured cycle counts.
[Producer findings](../../../propulsion-durability/docs/results/2026/11-27/crack-front-curvature-findings.md) ·
[Publisher data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

## An exact triple criterion

The scalar contrast is the outer-quarters projected area minus
the middle-half area on the registered 135 mm span. An outer-dominant
interval increases this contrast. A center-dominant interval decreases
it. With independent equivalent axial bow b, each interval is
expanded at both ends by c b, where c = 135/4 mm² per mm of bow.
The producer established this scale and the attainability of the
independent intervals.

A retained sequence forces an increase followed later by a decrease
if and only if some retained triple i < j < k has the lower
contrast at j above both upper bounds at i and k. Sufficiency follows
from the two net changes, each containing at least one consecutive
change of its sign. For necessity, take a checkpoint with the
smallest upper bound as a possible valley pivot. An incompatible
order to its left would have lower[j] > upper[i] for i < j at or
before the pivot. Then j is strictly before the pivot and exceeds
both upper bounds at i and the pivot. The corresponding argument
applies to the right. If neither conflict occurs, carrying the
maximum lower bound outward from the pivot constructs a feasible
nonincreasing-then-nondecreasing sequence. Such a sequence has no
earlier increase followed by a decrease.

It follows that the exact bow threshold for a retained mask is the
maximum over triples of max(0, lower[j] − max(upper[i],upper[k]))
divided by 2c, using the uncorrected bounds. The conclusion is
certified strictly below a positive threshold. Equality admits an
avoiding history. The independent audit recomputes the thresholds by
checking every possible valley instead of using the triple reduction.

## Omission and transfer

Enumerate all 256 planned masks for each specimen, including the
empty mask. For up to q omissions, the worst case occurs with
min(q, planned images) missing, because adding observed data can only
preserve or raise the threshold. Retain a worst omission and a
surviving triple when one exists. For a fixed budget, a deletion
that meets every certified triple erases the certificate. Exhaustive
mask comparison determines the smallest such deletion for the full
eight-image series.

Report the exact threshold frontier by planned count and omission
count. Choose the minimum-count donor schedule that certifies each
registered budget under the requested omissions, then evaluate its
ordinals on the other 40 N·m repeat. A separate common design uses
both histories. Every reported issue uses only scheduled observations
at or before that ordinal. The schedule design itself is retrospective.

    python3 -B -m unittest discover -s tests
    python3 -B run.py seal
    python3 -B run.py capture --freeze-sha256 FREEZE
    python3 -B run.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
    python3 -B audit.py --freeze-sha256 FREEZE --study-sha256 STUDY

Seal and capture apply to a fresh version. The attempt marker
precedes calculation. Replay and audit are read-only. In standalone
use, place the three verified producer files at the pinned relative
paths in the sibling repository directory. The evidence covers these
archived front histories and the modeled camera errors. Inspection
procedure, operating limits and performance on future specimens
remain separate questions.
