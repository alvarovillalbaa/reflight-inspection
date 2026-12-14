# Inspection decision margins after losing readings

With up to **two unavailable readings**, a four-vote threshold
fitted on the other specimen folds preserves all **40 flawed
referrals and 40 clean negative decisions** under a bounded
signal error of **±15.5 units** in the held-out NASA simulation.
The original four-vote threshold leaves one clean site unresolved
at zero error with the same omission allowance. The result
requires the stated decisions to hold for every allowed omission.
[NASA/TM-20220013822, Tables B.3 and B.4](https://ntrs.nasa.gov/citations/20220013822)

| Maximum unavailable readings | Quorum | Largest complete radius with inherited threshold (signal units) | Largest complete radius after margin calibration (signal units) |
| ---: | ---: | ---: | ---: |
| 0 | 2 | No complete result at zero | 69.6 |
| 1 | 5 | 48.3 | 51.8 |
| 2 | 4 | No complete result at zero | 15.5 |
| 3 | Any registered quorum | No complete result at zero | No training fit |

The table shows the largest held-out radius among the tested
margin-calibrated rules for each omission allowance. Thresholds
were fitted without held-out sites. The table's choice of quorum
uses the archived outcomes and remains descriptive. With up to
two omissions, the strongest inherited rule is five votes at
±8.2 units.

For four votes and two omissions, the training folds fitted
radii from **23.8 to 32.1** signal units. Applying each fold's
own fitted radius to its reserved sites leaves 39 flawed referrals,
38 clean negative decisions and three unresolved sites, including
one of the ten smallest flaws. An unresolved site receives no
definite decision. With three omissions, none of the 40
quorum-by-fold training roles can guarantee both decisions
even at zero signal error.

The audit enumerates all permitted omission sets and proves
the training threshold interval at each integer limit. Signal
errors act on the recorded 0.1-unit grid. The example is
simulated and its units do not establish a physical sensor
tolerance, detection probability or approval for inspection.
[Frozen method](../../../../successors/pod-quorum-margin-v1/README.md) ·
[Exact results](../../../../successors/pod-quorum-margin-v1/results/study.json) ·
[Verification](pod-quorum-margin-verification.json)
