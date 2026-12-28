# First definitive errors with nonzero gain and offset

With three affected channels, two missing readings and
an additive allowance of **±50 signal units**, the first
definitive missed flaw requires a gain error of **3.99%**
with the joint rule. Requiring agreement of both vote rules
raises that radius to **14.73%**. The first false-positive
radius rises from **8.23%** to **28.57%** under the same
conditions.
[NASA/TM-20220013822, Appendix B](https://ntrs.nasa.gov/api/citations/20220013822/downloads/20220013822.pdf#page=37) ·
[Offset-only predecessor](pod-first-definitive-error-findings.md)

| Additive allowance | Joint missed flaw | Agreement-only missed flaw | Joint false alarm | Agreement-only false alarm |
|---|---:|---:|---:|---:|
| 0 signal units | 23.20% | 31.79% | 44.30% | 64.65% |
| ±25 signal units | 13.59% | 23.26% | 26.26% | 46.61% |
| ±50 signal units | 3.99% | 14.73% | 8.23% | 28.57% |

The table gives the first attaining gain radii rounded for
display. The archived results resolve increments of one part
per million. Across all three additive allowances, all four
rules avoid definitive errors with at most two affected
channels and zero through four missing readings, throughout
the registered gain domain of 0% to 100%. For each allowance,
304 of 440 thresholds are attained and 136 remain unattainable
through the full gain domain.
[Exact curves and shared-mask witnesses](../../../../successors/pod-affine-calibration-v1/results/study.json)

Each perturbed signal has an additive offset and a multiplier
about the printed zero. The same chosen coefficients apply
to that channel at every site. Each witness uses one shared
mask of missing channels. The audit independently read the
800 source signals, swept 3,802 transition events and replayed
912 attaining assignments across the full panel. All 1,320
threshold decisions and the offset-only limit were reproduced
in a Gitless stage with networking disabled. Native AE-07
unit, split, replay, packet, FND-01 and source export checks
passed.
[Method](../../../../successors/pod-affine-calibration-v1/README.md) ·
[Verification](pod-affine-calibration-verification.json)

The thresholds are deterministic sensitivities in the simulated
panel. The study leaves physical instrument uncertainty, actual
review workload under affine error and probability of detection
open.
