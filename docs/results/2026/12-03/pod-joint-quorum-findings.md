# Inspection workload when either frozen quorum can resolve a site

At ±100 signal units of modeled calibration error with two
channels absent across the panel, combining the four- and
five-vote rules reduces the worst unresolved count from
**6 to 4 of 80 sites**. Four votes alone give a maximum of
7. The combination accepts a definitive decision when the
other branch agrees or remains unresolved, and refers
opposite definitive calls for review. Each branch uses its
original signal threshold and the same missing cells.
[NASA/TM-20220013822, Appendix B](https://ntrs.nasa.gov/citations/20220013822) ·
[Individual-rule comparison](../12-02/pod-mixed-omissions-findings.md)

| Calibration radius (signal units) | Shared missing channels | Better individual worst count across local budgets | Joint worst count across local budgets |
|---:|---:|---:|---:|
| 50 | 0, 1 or 2 | 2 | 1 |
| 100 | 0, 1 or 2 | 6 | 4 |
| 200 | 0 | 15 | 15 |
| 200 | 1 | 14 | 14 |
| 200 | 2 | 13 | 13 |

The reduction is strict on **949 of 3,864** checkpoint, shared
omission and local-budget combinations for the whole panel.
All strict reductions occur at the ±50 and ±100 checkpoints.
The maximum reduction is two sites. With zero shared missing
channels and a local budget of seven losses, the joint rule
already reaches its maximum of four sites at ±100. With one
shared missing channel, three local losses suffice.

For flawed sites alone, the combined worst count equals the
better individual count over the complete tested grid. At
±100 units, two flawed sites can still be unresolved. In
the attaining whole-panel witness with two shared omissions,
all four unresolved sites are clean. The class maximum can
come from a different panel. All definitive decisions agree
with the simulated labels throughout the enumerated family.

The audit independently checked 800 printed observations,
15,228,153 joint panel assignments, 48 budget curves and
528 attaining witnesses. Both isolated processes rejected
incorrect hashes, and the Python 3.11 replay reproduced the
study byte for byte. The native tests, frozen replay, split
checks, FND-01 validation and packet checks also passed.

The comparison uses the same simulated NASA worked example
and modeled missing-reading allowances. Inspection hardware,
field error rates and reviewer outcomes remain unmeasured.
[Frozen method](../../../../successors/pod-joint-quorum-v1/README.md) ·
[Exact curves](../../../../successors/pod-joint-quorum-v1/results/study.json) ·
[Verification](pod-joint-quorum-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/check_joint_quorum_export.py \
  --freeze-sha256 7ab658ada8f7e67715fbd0841c5a82ab28a8f0cdcbf14f31e538d9aff3c3a906 \
  --study-sha256 a6573410c24500b496c8f0b9e8cf03416df11b05d543654e488341581582e416 \
  --replay-python python3.11 --audit-python python3.12
```
