# First reference-assisted referral under gain drift

The [reference-noise study](../pod-affine-reference-noise-v1/README.md)
held the affine calibration constant across the reference and the panel.
This study keeps its simulated panel, vote thresholds, shared omissions
and sparse channel faults. It allows each affected channel's gain to
change after the reference acquisition. The gain change is an additive
change to the multiplier. It stays fixed for that channel across the panel.

An affected channel has reference reading `(1 + g)r + b + e` and panel
reading `(1 + g + d)x + b`. The reference level is `r`, the source signal
is `x`, reference noise is `e`, and the gain change is `d`.
Unperturbed channels have `g = b = d = 0` and can still have reference noise.
Both latent explanations must match the two reported readings.

Subtracting the reference reading from the panel reading removes the
offset within each explanation. The centered signal then depends on
the initial gain through `g(x-r)` and the gain change through `d x`.
The [protocol](protocol.json) fixes the reference design interval and the
base gain and readout-noise allowances. Compute the infimum drift
halfwidth admitting a referral, including whether the endpoint admits
the referral. The exact design sweep tests every change of order among
channel thresholds. The audit independently enumerates compatible vote
changes, covers the reference interval and reads back both interpretations
of each witness.

Thresholds describe this synthetic panel and its decision rule. Actual
time-dependent calibration and physical detection performance require
separate evidence.

[Findings](../../docs/results/2026/12-04/pod-affine-reference-drift-findings.md) ·
[Verification](../../docs/results/2026/12-04/pod-affine-reference-drift-verification.json)
