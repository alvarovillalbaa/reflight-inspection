# Gain drift between the reference and the panel

At **±15% initial gain error** and **±3 signal units** of reference
readout error, the best reference placement in the 200–240 range is
approximately **204.58895 signal units**. It guarantees zero referrals
for gain changes strictly below **0.258388 percentage points** in
magnitude. References at 200, 220 and 240 can all require referral
even at zero gain change under those same allowances.

| Initial gain halfwidth | Reference noise halfwidth | Best reference level | First-referral drift halfwidth, percentage points |
|---:|---:|---:|---:|
| 5% | 0 | 200 | 1.931178 |
| 5% | 1 | 200 | 1.441342 |
| 5% | 2 | 200 | 0.951506 |
| 5% | 3 | 200 | 0.461670 |
| 15% | 0 | 208.64880 | 1.702268 |
| 15% | 1 | 207.58021 | 1.238060 |
| 15% | 2 | 206.08458 | 0.748224 |
| 15% | 3 | 204.58895 | 0.258388 |

The table rounds the maximizing levels and thresholds. The exact values
and endpoint witnesses are archived. Each listed threshold admits a
first referral at equality on the simulated panel. With zero initial
gain error, any reference in the design interval gives the same margin
for each selected noise bound.

The same fixed and optimized thresholds apply with either two or three
affected channels and two shared omissions. For a fixed reference level
the plausible explanations expand as either the initial gain or the noise
allowance increases. The 15% and 3-unit corner therefore also determines
the best guarantee against all smaller gain and noise halfwidths within
those ranges under the same channel and omission model.

The affine offset is fixed between the reference and panel. The gain
change applies to affected channels and stays fixed across the panel.
The previously fixed 200-unit threshold belongs to the five-vote arm.
The dataset is the archived simulated signal-response example from
NASA's inspection study guide. Physical calibration and detection
performance require separate evidence. [NASA worked example](https://ntrs.nasa.gov/citations/20220013822)

The independent audit reconstructs the same received reference and
panel values from the conflicting latent interpretations. It separately
enumerates the compatible vote changes and covers every point in the
continuous reference placement interval at the reported optimum.
It checks 120 literal witnesses, 4,980 fixed-placement assignments and
202 placement fragments. The network-denied replay matches the capture
byte for byte. The original inspection benchmark also passes its
Gitless replay, split and packet checks, and all 16 FND-01 envelopes.

[Protocol](../../../../successors/pod-affine-reference-drift-v1/protocol.json) ·
[Exact output](../../../../successors/pod-affine-reference-drift-v1/results/study.json) ·
[Verification](pod-affine-reference-drift-verification.json)
