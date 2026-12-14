# Site-level false alarms and corroborating inspection readings

This study uses the same four specimen-code folds and the same
simulated NASA panel of 40 flawed and 40 unflawed sites as the
[crossed review study](../pod-crossed-review-v1/README.md). All ten
readings at a test site are withheld from calibration.
[NASA/TM-20220013822, Tables B.3 and B.4](https://ntrs.nasa.gov/citations/20220013822)

For a rule requiring *k* positive readings, a site's decision score
is its *k*th largest signal. The training budget counts only
unflawed sites with a positive decision. With *n* calibration
sites and allowance *b*, select the `(n - b)`th ascending score
or the inherited floor of 200, whichever is greater. Use a strict
threshold so signal ties never add a positive vote.

Request readings in order until *k* positives confirm a referral or
`11 - k` nonpositives make it impossible. The rule gives the same
decision as using all ten readings. For a uniformly random order and
*f* positive signals, the expected number of readings is
`11k / (f + 1)` when *f* reaches *k*, and `11(11 - k) / (11 - f)`
otherwise. A separate enumeration of equally likely positive-reading
positions verifies the complete stopping distribution.

Under the hypothetical model of independent identically distributed
unflawed calibration sites and a panel and vote rule fixed in advance,
the order-statistic assurance that the population site false-call
probability is at most α is at least `P(Binomial(n, α) ≥ b + 1)`.
The bound is attained for continuous scores without an active floor.
This assurance describes a future calibration design. The four
overlapping folds supply descriptive held-out counts.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/pod-site-quorum-findings.md) · [Verification](../../docs/results/2026/11-25/pod-site-quorum-verification.json)
