# Exact review workload under gain and offset errors

With two shared omissions, up to three affected channels, a gain error bounded
by **±5%** and an offset bounded by **±50 signal units**, the joint rule can
definitively miss one flaw while referring zero sites. Under the same bounds,
requiring agreement avoids all definitive errors and can refer up to **six of
80 sites**, including up to **two of 40 flawed sites**. The joint rule can refer
up to two sites. At **±15%**, both rules can miss one flaw with zero referrals.
[Full extrema and fixed-calibration witnesses](../../../../successors/pod-affine-workload-v1/results/study.json)

Each entry gives the separate worst-case counts for total referrals, flawed
referrals, false negatives and false positives, in that order. Each maximum can
occur under a different fixed assignment. An omission applies to all 80 sites.

| Affected channels, up to | Gain halfwidth | Four-vote | Five-vote | Joint | Agreement |
|---:|---:|---:|---:|---:|---:|
| 2 | 0% | 3 / 2 / 0 / 0 | 2 / 1 / 0 / 0 | 1 / 1 / 0 / 0 | 3 / 2 / 0 / 0 |
| 2 | 3% | 3 / 2 / 0 / 0 | 3 / 1 / 0 / 0 | 1 / 1 / 0 / 0 | 3 / 2 / 0 / 0 |
| 2 | 5% | 3 / 2 / 0 / 0 | 3 / 1 / 0 / 0 | 1 / 1 / 0 / 0 | 3 / 2 / 0 / 0 |
| 2 | 15% | 4 / 2 / 0 / 0 | 3 / 2 / 0 / 0 | 2 / 2 / 0 / 0 | 5 / 2 / 0 / 0 |
| 3 | 0% | 3 / 2 / 0 / 0 | 4 / 2 / 0 / 0 | 1 / 1 / 0 / 0 | 4 / 2 / 0 / 0 |
| 3 | 3% | 4 / 2 / 1 / 0 | 4 / 2 / 0 / 0 | 2 / 1 / 0 / 0 | 5 / 2 / 0 / 0 |
| 3 | 5% | 4 / 2 / 1 / 0 | 5 / 2 / 0 / 0 | 2 / 1 / 1 / 0 | 6 / 2 / 0 / 0 |
| 3 | 15% | 6 / 2 / 1 / 0 | 7 / 2 / 1 / 1 | 3 / 2 / 1 / 1 | 8 / 2 / 1 / 0 |

With up to two affected channels, all four rules avoid definitive errors across
the four checkpoints. Agreement needs up to five referrals at 15% and the joint
rule needs up to two. With up to three affected channels, the four-vote rule
can already miss a flaw at 3%, while both combined rules still avoid definitive
errors. The first-error predecessor gives finer gain resolution between these
checkpoints. [First-error predecessor](pod-affine-calibration-findings.md)

The study exhausts the distinct pairs of channel vote masks in each continuous
calibration rectangle using exact rational arithmetic. It enumerates
46,899,524 assignments indexed by the omitted channels, the selected channels
and their vote-mask pairs at the largest checkpoint across both budgets. The
same vote pattern can occur under multiple channel selections. The separate
audit reconstructs all 40 vote-mask sets from the printed source and recomputes
the maxima using packed literal vote counts. It evaluates all 128 attaining
witnesses against the 80 individual specimens. The Gitless workload replay and
audit use CPython 3.12 and 3.11 respectively. The native AE-07 checks use
CPython 3.14. [Method](../../../../successors/pod-affine-workload-v1/README.md) ·
[Verification](pod-affine-workload-verification.json)

The bounds apply to this exposed simulated panel and the inherited fold
thresholds. A referral is a routing decision for one specimen. Physical
instrument uncertainty, representative probability of detection and review time
still need separate evidence.
