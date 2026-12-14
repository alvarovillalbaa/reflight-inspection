# Inspection review when missing channels vary by specimen

At ±100 signal units of modeled calibration error, the combined
four- and five-vote rule refers at most **4 of 80 specimens** even
when each specimen can lose a different pair of readings. The
five-vote rule alone can refer 6 and the four-vote rule can refer 7.
The best worst-case total for flawed specimens alone stays at 2.
The study uses the 80 unique specimen IDs in the simulated
signal-response example. [NASA/TM-20220013822, Appendix B](https://ntrs.nasa.gov/citations/20220013822)

| Calibration radius (signal units) | Four-vote with 1 / unrestricted pairs | Five-vote with 1 / unrestricted pairs | Joint with 1 / unrestricted pairs | Joint flawed maximum |
|---:|---:|---:|---:|---:|
| 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 |
| 10 | 0 / 0 | 1 / 1 | 0 / 0 | 0 |
| 15.5 | 0 / 0 | 1 / 1 | 0 / 0 | 0 |
| 25 | 1 / 1 | 1 / 1 | 1 / 1 | 1 |
| 50 | 3 / 3 | 2 / 2 | 1 / 1 | 1 |
| 100 | 7 / 7 | 6 / 6 | 4 / 4 | 2 |
| 200 | 40 / 40 | 13 / 15 | 13 / 15 | 2 |
| 300 | 40 / 40 | 13 / 15 | 13 / 15 | 2 |

Two distinct outage pairs attain the unrestricted maximum at
every checkpoint, for all three rules and both scoring scopes.
At ±200 and ±300 the joint rule and five-vote rule therefore
need a second pair to reach 15. All other reported maxima
can be attained with one shared pair. The joint rule's strict
whole-panel advantage over the better individual rule occurs at
±50 and ±100, with one and two fewer referrals respectively,
at every allowed diversity limit. Each rule and scope is maximized
separately, so the worst flawed count can come from a different
assignment than the worst panel total.

An attaining joint witness at ±200 shifts printed inspector
columns 1 and 5 by +191.9 and +190.8 signal units. It omits
columns 6 and 8 for 78 specimens and columns 2 and 10 for the
other two. This yields 15 unresolved clean specimens. The JSON
records the exact assignment using zero-based channel indices.
Across the enumerated family, both branches' definitive calls
agree with the simulated labels and with each other whenever
both are definitive. [Machine-readable curves and witnesses](../../../../successors/pod-outage-diversity-v1/results/study.json)

The study keeps calibration common across the panel and changes
only the allowed number of different omitted pairs. The computation
examines 409,482 calibration states and all 45 possible pairs for
each state. The independent audit reconstructs the vote states from
800 printed readings, recomputes the coverage frontiers and verifies
240 attaining assignments. The endpoints also match the earlier shared
pair and independently missing site controls. The isolated replay
reconstructs the first result byte for byte.
[Frozen method](../../../../successors/pod-outage-diversity-v1/README.md) ·
[Verification](pod-outage-diversity-verification.json)

The native Python 3.14 source export passed the 26 unit tests,
archived pilot and original main replay, corrected main replay,
analysis, split, delivery and packet checks. The packet from the
exported CLI matched the reference bytes. FND-01 validation in an
existing environment passed 16 envelopes, the linked bundle
and three tamper controls.

This is a deterministic stress test on simulated data. Physical
probability of detection, observed outage frequencies and human
review outcomes remain unmeasured.

## Reproduce the verification

```sh
python3.12 -B tools/check_outage_diversity_export.py \
  --freeze-sha256 2aa7daa05264f9a1478feac23ed9341842134a46de3b1b55edbade4273b402fc \
  --study-sha256 9dc7479cebb0df337e8c037f34ce3d44ff0721df8aa9f61650dc20daafacc552 \
  --replay-python python3.11 --audit-python python3.12
```
