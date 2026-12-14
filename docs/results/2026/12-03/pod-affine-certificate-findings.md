# Certifying decisions on the simulated inspection panel

With two missing channels, up to three miscalibrated channels, ±5% gain and
±50 signal units of offset, one archived panel requires 31 of 80 sites to be
reviewed. At most 43 sites can require review under any one allowed shared
calibration. The previous joint rule's missed-defect witness now refers the
missed specimen on a panel that sends nine sites to review, including two
flawed specimens. If all delivered readings are unchanged, the worst omission
pair still produces 19 reviews at that inference budget.

A site receives a definitive call only if every compatible complete set of
signals gives that same call under the frozen joint rule. The actual complete
signal vector is one of these possibilities, so every definitive call agrees
with the complete-data rule. That rule agrees with all 80 simulated labels.
This guarantee applies to the exposed panel as long as the assumed fault model
holds. It also applies when the faults are fixed across sites, because the local
test admits every observation that such a shared calibration can produce.

## Referrals among the same 80 simulated specimens

| Maximum affected channels | Gain halfwidth | Most reviews with unchanged delivered signals | Attained lower bound | Proven upper bound |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 0% | 9 | 14 | 37 |
| 2 | 3% | 12 | 19 | 39 |
| 2 | 5% | 15 | 23 | 41 |
| 2 | 15% | 24 | 37 | 43 |
| 3 | 0% | 11 | 22 | 43 |
| 3 | 3% | 17 | 28 | 43 |
| 3 | 5% | 19 | 31 | 43 |
| 3 | 15% | 33 | 41 | 44 |

Each row retains two shared omissions and ±50 signal units of offset. The lower
bound is the largest count attained on the archived calibrations or with
unchanged delivered signals. For each omission pair, the upper bound counts
sites for which at least one allowed calibration forces review and then takes
the largest count over pairs. The calibrations that force review at individual
sites may differ, so the exact worst shared-panel workload remains open. At the
primary checkpoint at most three of the 40 flawed specimens require review.

This approach uses the received readings at each site and leaves the erased
signals unrestricted. A decision can still be scored against the labels, which
are used only after classification. The guarantee depends on the specified
calibration bounds and on the complete-data rule. Physical probability of
detection, calibration stability and human review time remain unmeasured.

The audit recomputed 28,800 site–omission–checkpoint comparisons and 128 archived
panel cases using exact inverse interval corners and dynamic programming. It
shares the source panel, decision criteria and aggregation with the primary
calculation. The Gitless replay reproduced the frozen study bytes on Python
3.12.14, and the independent audit ran on Python 3.14.7.

[Protocol and replay](../../../../successors/pod-affine-certificate-v1/README.md) ·
[Frozen results](../../../../successors/pod-affine-certificate-v1/results/study.json) ·
[Verification](pod-affine-certificate-verification.json) ·
[Predecessor](pod-affine-workload-findings.md)
