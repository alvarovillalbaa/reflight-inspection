# One exact reference can eliminate referrals on the simulated panel

One exact reference input at 200 or 220 signal units per available channel
reduces the worst workload to **zero reviews of 80** across all eight tested
gain and channel-budget combinations. In the primary case, ±5% gain and ±50
signal units of offset with two shared omissions and up to three affected
channels, the no-reference maximum was 41. At ±15% gain it was 43. The new
certificate preserves all 80 complete-data decisions under the modeled faults.

## Exact total review maxima

| Maximum affected channels | Gain halfwidth | No reference | Reference 0 | Reference 200 | Reference 220 | Reference 240 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 0% | 21 | 0 | 0 | 0 | 0 |
| 2 | 3% | 27 | 1 | 0 | 0 | 0 |
| 2 | 5% | 29 | 3 | 0 | 0 | 0 |
| 2 | 15% | 42 | 8 | 0 | 0 | 1 |
| 3 | 0% | 32 | 0 | 0 | 0 | 0 |
| 3 | 3% | 38 | 1 | 0 | 0 | 0 |
| 3 | 5% | 41 | 3 | 0 | 0 | 0 |
| 3 | 15% | 43 | 10 | 0 | 0 | 1 |

The reference and the specimen readings pass through the same fixed affine
calibration. Subtracting the measured reference displacement leaves a residual
gain error about the reference value. In the worst case the gain and offset
cancel at the reference, so the reference reading appears nominal even on an
affected channel. At a 220-unit reference and 15% gain, the largest shift of
any vote threshold is three signal units. At the 240-unit reference, the one
referral in the 15% cases is a flawed specimen.

The auditor checked 60,480 combinations of reference, gain bound, omissions
and affected-channel set. It used reciprocal gain coordinates to reconstruct
the possible vote profiles and replayed all 96 maximum witnesses with the
general reference-aware decision. It also checked the relation between the
original and nominal reference displacements on 2,560 archived specimen
observations. The preceding no-reference maxima remain separately archived.

The calculation assumes eight exact reference readings, one per available
channel, and stable calibration across the reference and the specimen readings.
It gives deterministic results on the reused simulated panel. Reference
accuracy, drift between readings, physical detection and the time required
to take and review the extra readings remain open.

[Protocol](../../../../successors/pod-affine-reference-v1/README.md) ·
[Frozen results](../../../../successors/pod-affine-reference-v1/results/study.json) ·
[Verification](pod-affine-reference-verification.json) ·
[No-reference comparison](pod-affine-shared-certificate-findings.md)
