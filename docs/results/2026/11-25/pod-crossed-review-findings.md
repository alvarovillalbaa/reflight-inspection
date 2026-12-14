# Held-out site thresholds in NASA's crossed inspection example

Tables B.3 and B.4 report signals for 40 flawed and 40 unflawed example sites
read by the same ten inspectors. NASA describes a worked example and assigns
it to no particular inspection method. The study retains the
[source PDF](../../../../successors/pod-crossed-review-v1/source/nasa-tm-20220013822.pdf),
the [extracted values](../../../../successors/pod-crossed-review-v1/source/signals.csv),
and [source metadata](../../../../successors/pod-crossed-review-v1/source.json).
[NASA/TM-20220013822](https://ntrs.nasa.gov/citations/20220013822)

The [frozen protocol](../../../../successors/pod-crossed-review-v1/protocol.json)
holds out all ten readings at each evaluated site. Each of four folds uses
30 other unflawed sites to calibrate thresholds and leaves ten sites per
stratum for evaluation. Thresholds flag signals strictly above the cutoff
and respect the published signal floor of 200. With a nominal 1% training
budget, the allowed integer counts per fold are 3 of 300 calibration readings
for the common threshold, 0 of 30 for an individual threshold, and 2 of 270
for the threshold learned without the evaluated inspector. The budget governs
calibration. Held-out false alarms are measured separately.

| Threshold at 1% training budget | Flawed readings flagged (of 400) | Smallest flaw quartile flagged (of 100) | Unflawed readings flagged (of 400) | Unflawed sites with any flag (of 40) |
| --- | ---: | ---: | ---: | ---: |
| Common | 386 | 86 | 5 | 5 |
| Inspector-specific | 385 | 85 | 8 | 8 |
| Common, omitting the evaluated inspector from calibration | 385 | 85 | 4 | 4 |
| Fixed at the reported cutoff of 600 | 294 | 19 | 0 | 0 |

On paired held-out readings, individual calibration recovered one flawed
reading and lost two relative to the common threshold. It added four
unflawed flags and removed one. Omitting the evaluated inspector removed
one flawed flag and one unflawed flag. At the 5% budget, common and omitted
inspector thresholds make the same decisions (393 flawed and 16 unflawed
flags). Individual thresholds flag 390 flawed and 14 unflawed readings.
At 10% the floor of 200 produces identical decisions in all learned arms
(393 flawed and 16 unflawed flags).

Zero unflawed flags at 600 illustrate the choice of unit. If the 400 readings
were independent Bernoulli trials, the one-sided 95% zero-event upper bound
for a reading would be 0.7461%. This panel reads the same sites repeatedly.
With independent, identically distributed sites and a fixed inspector panel,
the corresponding bound for any flag at a site is 7.2158% across 40 unflawed
sites. These calculations concern different events. The site calculation
is conditional on the stated assumptions and supplies no physical
inspection reliability claim.

These finite-panel results measure threshold behavior for one worked
example. Qualification requires independent specimens, a specified
procedure, and retained physical inspection outcomes. The calculation
does not observe reviewer dispositions.

- [Protocol, source and reproduction commands](../../../../successors/pod-crossed-review-v1/README.md)
- [All held-out decisions and calibration records](../../../../successors/pod-crossed-review-v1/results/study.json)
- [Verification](pod-crossed-review-verification.json)
