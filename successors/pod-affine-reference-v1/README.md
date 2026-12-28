# Reference measurements and certification workload

Each available channel receives one common, exactly known reference input
`r`. The channel applies the same fixed gain and offset to the reference and
to all 80 specimen readings. The study keeps two shared omissions, the
registered gain and offset bounds and the sparse calibration budget. The
frozen complete-data threshold rule stays the same. Reference levels are
zero, the first arm's threshold, and the round levels 220 and 240 that bracket
the second arm's fold thresholds. The primary level is 220 signal units.

With `d` equal to the measured reference minus `r`, subtract `d` from each
observed specimen reading `u`. A candidate gain `g` requires offset
`b = d - r*g`. Its corrected reading is `u-d = x+g*(x-r)` for nominal
specimen signal `x`. The feasible gains are the closed intersection of the
original gain interval with the offset constraint. If `d` is nonzero, that
channel must count against the sparse budget. With zero `d`, identity remains
possible. The decision certifies only unanimous complete-data outcomes.

## Why silent reference faults suffice for the worst case

At every registered level and gain bound, `r*gain_halfwidth` is at most the
offset allowance. Any adversarial set of gains can therefore instead use
offsets `-r*g`. This makes all delivered references nominal while preserving
every corrected specimen reading. Every compatible alternate gain vector
under the original references remains compatible under this replacement, with
offsets `-r*g'` and no increase in affected-channel count. The new compatible
set is at least as large. Any site that required review still requires review.
The silent case is also a member of the original calibration domain, so its
worst workload is exact for the whole reference-aware rule. The argument
holds for total workload and for either scoring class.

In the silent case the protected positive threshold is `t+gain_halfwidth*|t-r|`.
The protected negative threshold is `t-gain_halfwidth*|t-r|`. The nominal
threshold `t`, the protected threshold and the observed signal are compared
strictly for a positive vote. The prior sparse vote-count rule then certifies
each arm. A channel's finite set of attainable four-component vote profiles
comes from the threshold crossings and the open intervals between them.
The bounded product search covers all erasure pairs and affected sets. The
audit enumerates profiles in reciprocal gain coordinates, verifies upper
bounds separately from the maximizing search, and rechecks every witness
through the full reference-constrained decision.

The reported savings concern referral counts on the same exposed simulated
panel. Exact reference input, exact reference readout, unchanged calibration
between reference and specimens, and the sparse-error bounds are assumptions.
The study supplies no physical validation or measurement time estimate.
