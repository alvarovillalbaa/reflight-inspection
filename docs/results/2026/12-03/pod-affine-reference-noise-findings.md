# Reference placement with bounded readout error

At ±5% gain, an exact nominal reference level of **200 signal units** guarantees
zero referrals as long as each reference readout error has magnitude strictly
below **3.9425 units**. The previously emphasized 220-unit level reaches a
first referral at 3.3575 units. At ±15% gain, placing the reference at **203.8
units** raises the first-referral halfwidth to **3.5275 units**. At 200 and 220
the corresponding thresholds are 2.9575 and 1.7725 units.

## First possible referral on the same simulated panel

| Gain halfwidth | Reference 0 | Reference 200 | Reference 220 | Reference 240 | Maximizing reference within 200–240 | Maximum threshold |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 4.1500 | 4.1500 | 4.1500 | 4.1500 | Any in range | 4.1500 |
| 3% | 0 | 4.0255 | 3.6745 | 3.0745 | 200 | 4.0255 |
| 5% | 0 | 3.9425 | 3.3575 | 2.3575 | 200 | 3.9425 |
| 15% | 0 | 2.9575 | 1.7725 | 0 | 203.8 | 3.5275 |

All thresholds are in printed signal units of absolute reference readout error.
The same values hold with up to two or three affected channels, two shared
omissions and ±50 units of calibration offset. Each listed threshold is
attained by a flawed specimen whose received readings are also compatible
with a different complete-data decision. A zero threshold means referral is
possible even with an exact reference readout.

The reference-noise model allows one additive error on each available channel's
reference readout. A healthy channel can also have reference readout error.
The specimen readout and reference retain the same affine gain and offset.
The counterexamples use a single calibration and reference observation on each
available channel, which can be held fixed over the full panel. This gives an
exact first referral. The maximum workload above that threshold remains open.

The audit enumerated 1,140 candidate flip assignments for the fixed placements
and reported optima, verified 40 exact counterexamples, and covered the
continuous placement interval with 187 feasible-placement fragments. It
reconstructed paired specimen and reference readouts and checked equality
of both readings for every changed channel. All 80 nominal decisions and the
zero-noise comparison are inherited from the pinned simulated panel.

The earlier exact-reference method description swapped the names of the two
vote arms when describing the selected reference levels. The five-vote arm
uses the fixed 200-unit threshold. The four-vote arm uses the fold-specific
228.2, 236.5 and 239.5 thresholds. Both studies use these values and arm
assignments in code. The earlier frozen results and documentation are retained.

Reference input error, time-dependent calibration drift and physical inspection
performance still require evidence. The modeled halfwidths are worst-case
limits for this panel and error model.

[Protocol](../../../../successors/pod-affine-reference-noise-v1/README.md) ·
[Frozen results](../../../../successors/pod-affine-reference-noise-v1/results/study.json) ·
[Verification](pod-affine-reference-noise-verification.json) ·
[Exact-reference comparison](pod-affine-reference-findings.md)
