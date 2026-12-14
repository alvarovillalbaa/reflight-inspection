# Missing inspection readings and site-level referral

Use the 80 published simulated sites and the held-out specimen folds
from the [complete-panel study](../pod-site-quorum-v1/README.md).
Enumerate every missing-inspector set of up to three inspectors.
For a given set, compare the frozen complete-panel threshold with a
threshold calibrated on the same available inspectors in the clean
training sites. Each model requires the same number of positive votes
and uses the same strict comparison. [NASA worked example](https://ntrs.nasa.gov/citations/20220013822)

The available-panel score is the signal in the quorum's descending
rank. Removing readings cannot increase this score. If the missing
set can vary by site, the greatest available-panel score over all
sets is the original full-panel score because a mask can retain
the highest signals. Therefore the largest mask-specific threshold
is the smallest common threshold that meets the training budget on
every mask. The study checks this identity and reports held-out
outcomes separately, including the union of unflawed sites referred
by at least one mask.

The second comparison preserves the original full-panel decision
rule and treats unavailable readings as hidden votes. With `v`
observed positive readings, `m` missing and quorum `k`, the full
decision is already positive if `v >= k` and already negative if
`v + m < k`. Otherwise it is indeterminate. Reporting a complete
decision for those remaining sites requires more information.
Counts of readings and masks are evidence from the simulation.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/pod-missing-readings-findings.md) · [Verification](../../docs/results/2026/11-25/pod-missing-readings-verification.json)
