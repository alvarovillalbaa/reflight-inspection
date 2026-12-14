# Site-level false alarms in a repeated-read inspection example

At the 1% training budget per site, requiring two positive readings
instead of one left the held-out counts unchanged. Both rules referred
**40 of 40 flawed sites**, including the ten smallest, and **one of 40
unflawed sites**. They flagged different unflawed sites. The primary
criterion required more small-flaw referrals at no additional false
calls, and it was unmet. NASA identifies these data as a simulated
worked example. [Frozen protocol](../../../../successors/pod-site-quorum-v1/protocol.json) · [NASA/TM-20220013822](https://ntrs.nasa.gov/citations/20220013822)

| Decision rule | Flawed site referrals | Smallest ten | Unflawed site referrals | Mean reads, flawed | Mean reads, unflawed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Any positive, original pooled 1% budget per reading | 40/40 | 10/10 | 5/40 | 1.046 | 9.438 |
| Any positive, 1% budget per site | 40/40 | 10/10 | 1/40 | 1.113 | 9.888 |
| Two positives, 1% budget per site | 40/40 | 10/10 | 1/40 | 2.045 | 9.206 |
| Three positives, 1% budget per site | 40/40 | 10/10 | 0/40 | 3.060 | 8.324 |
| Any positive, published cutoff of 600 | 36/40 | 6/10 | 0/40 | 2.308 | 10.000 |

The reading means assume a uniformly random order and stop when
the decision is determined. Site calibration with one vote reduces
the five false site referrals from the reading-calibrated threshold
to one. With three through seven votes, every fold selects the
inherited signal floor of 200 and the held-out counts remain
40 flawed referrals and zero unflawed referrals. At eight votes
one small flaw is missed, and at ten votes four are missed.
These additional vote counts are descriptive comparisons.
[All thresholds and site outcomes](../../../../successors/pod-site-quorum-v1/results/study.json)

## Ordering the ten readings

A secondary analysis learned one order per fold by minimizing the
number of readings on the sixty other sites. The subset search finds
the exact optimum for each of 120 training problems. It reproduces
all 2,400 held-out decisions. At the 1% budget with three required
votes, the learned order averaged **5.688 reads per site**, compared
with 5.663 in printed inspector order and 5.692 for a uniformly
random order. Exact training optimization does not establish a
held-out workload gain. [Frozen order protocol](../../../../successors/pod-site-quorum-v1/order-protocol.json) ·
[Order results](../../../../successors/pod-site-quorum-v1/results/order.json)

## What the calibration sample can support

Each fold calibrates on 30 unflawed sites and allows zero training
site referrals at 1%. Under hypothetical independent draws and a
fixed panel and vote rule, the rank-based lower assurance for 1%
population false calls is **26.03%**. It equals the true assurance
for continuous scores with no active signal floor. With zero
training referrals allowed, **299 independently sampled unflawed
calibration sites** are needed for the same rank argument to reach
95% assurance. This calculation concerns a future calibration design.
The held-out folds share calibration sites, and the ten readings per
site are repeated judgments. Actual inspector timing, independent
physical specimens and procedure qualification remain open.
[Verification](pod-site-quorum-verification.json)
