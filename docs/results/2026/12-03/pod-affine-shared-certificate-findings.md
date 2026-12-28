# Exact worst-case workload under shared affine calibration

At ±5% gain and ±50 signal units of offset, with two omitted channels and up
to three miscalibrated channels, the maximum is **41 reviews across 80 simulated
specimens**. The previous bounds were 31 and 43. One maximizing calibration
refers 39 clean and two flawed specimens. The separate maximum for flawed
specimens is three. The separate clean maximum is 40. These class maxima are
attained on different panels.

## Maxima across shared calibrations

| Maximum affected channels | Gain halfwidth | Total reviews | Flawed reviews | Clean reviews |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 0% | 21 | 2 | 20 |
| 2 | 3% | 27 | 2 | 26 |
| 2 | 5% | 29 | 2 | 28 |
| 2 | 15% | 42 | 3 | 40 |
| 3 | 0% | 32 | 3 | 31 |
| 3 | 3% | 38 | 3 | 37 |
| 3 | 5% | 41 | 3 | 40 |
| 3 | 15% | 43 | 4 | 40 |

Each row retains two shared omissions and ±50 signal units of offset. Each
affected channel applies the same affine transformation across all 80 readings.
The inferred fault budget has the same size as the applied fault budget.
At 15% gain and three affected channels, 43 reviews are attained with 40 clean
and three flawed referrals. Referring all 40 clean and four flawed specimens
under a single allowed calibration is impossible on this panel.

Every definite decision agrees with the frozen complete-data joint rule,
which agrees with all 80 simulated labels. The analytical corner bound uses
the monotonic response of each class. It closes the primary case directly.
The exact search over attainable threshold profiles closes the remaining gaps.
It checked the joint calibration objective after separating the per-class
bounds, since increasing and decreasing a channel can have opposite effects
on which specimens require review.

The audit matched all 15,120 support-wise bounds and read back 24 witnesses
through the prior per-site implementation. It independently constructed the
threshold arrangements used by the search and used complementary vote counts
to reproduce all 24 maxima. The source panel and finite search structure are
shared. These results establish workload and decision consistency on the same
simulated cases. Physical calibration bounds, representative probability of
detection and reviewer service times remain open.

[Protocol](../../../../successors/pod-affine-shared-certificate-v1/README.md) ·
[Frozen results](../../../../successors/pod-affine-shared-certificate-v1/results/study.json) ·
[Verification](pod-affine-shared-certificate-verification.json) ·
[Predecessor](pod-affine-certificate-findings.md)
