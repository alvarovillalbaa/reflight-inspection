# Site-level missing readings increase inspection workload

At ±200 signal units of modeled calibration error, the
five-vote rule leaves at most **13 of 80 sites unresolved**
when the same two channels are absent across the panel.
With site-specific omissions, the maximum rises to **15**.
It takes **29 local missing readings** to attain that maximum
while respecting the same limit of two missing readings per site.
[NASA/TM-20220013822, Appendix B](https://ntrs.nasa.gov/citations/20220013822)

| Quorum | Channels missing panel-wide | Maximum with zero local losses | Maximum with eight local losses | Maximum across local budgets | First local budget attaining that maximum |
|---|---:|---:|---:|---:|---:|
| Four votes | 0 | 0 | 6 | 40 | 75 |
| Four votes | 1 | 5 | 13 | 40 | 35 |
| Four votes | 2 | 40 | 40 | 40 | 0 |
| Five votes | 0 | 0 | 4 | 15 | 29 |
| Five votes | 1 | 1 | 9 | 14 | 13 |
| Five votes | 2 | 13 | 13 | 13 | 0 |

With one common omission, each site can lose one additional
reading locally. With two common omissions the per-site budget
is already exhausted. Each row maximizes workload within its
own calibration and omission family. One missing channel
removes 80 readings before the local budget is spent.

The five-vote witness with 15 unresolved decisions affects
15 clean sites. Maximizing over the 40 flawed sites alone at
±200 units gives at most two unresolved sites for both rules.
The first local budget reaching two flawed sites with all
channels present panel-wide is two readings for four votes and
three for five votes. At ±15.5 units the four-vote rule resolves
all sites across the tested omissions. The five-vote maximum
at that radius is one flawed site. Every definitive decision
matches the simulated labels through ±300 units.
[Complete curves and attaining panels](../../../../successors/pod-mixed-omissions-v1/results/study.json)

The independent audit reparsed 800 readings and checked
7,991,959 panel vote assignments, all 96 local-budget curves,
1,056 explicit witnesses and all 12,004 inherited no-local
comparisons. The isolated Gitless runs reproduced the first
capture and rejected incorrect pins.
[Method](../../../../successors/pod-mixed-omissions-v1/README.md) ·
[Verification](pod-mixed-omissions-verification.json)

These are worst-case referral counts for an 80-site simulated
panel, conditional on the frozen vote thresholds and stated
loss model. How often these patterns occur and how reviewers
resolve them remain unmeasured.

## Reproduce the verification

```sh
python3.12 -B tools/check_mixed_omissions_export.py \
  --freeze-sha256 1f5e0aa6b2e115643b8b2443a7cce21963eda401a7b556bb994e26e64279df9b \
  --study-sha256 6e4e0056579e1e386d592ada5d894975b8790baee1c6c9309fe6ed45a0f6d615 \
  --replay-python python3.11 --audit-python python3.12
```
