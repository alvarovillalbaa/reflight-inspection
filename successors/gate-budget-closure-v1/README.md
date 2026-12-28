# Exposure ceilings in the ideal inspection model

An earlier uniform-gate likelihood test divides the full exposure
budget E equally across K gates. The underlying adaptive model
permits spending any amount up to E. A design using less exposure
can avoid saturating the gates and remain admissible at the larger
budget.
[Likelihood analysis](../gate-likelihood-v1/README.md) ·
[Registered probes](protocol.json)

A known design that meets error target α using no more than E and
K remains a witness for any larger resource ceilings and any
weaker error target. An exclusion transfers in the reverse
direction. These implications preserve the same pair and channel
law. Each transferred decision links its original grid row.

For the still-open pairs and gate counts, evaluate the registered
shorter gate durations under the same normalized exposure units.
Discard candidates whose total is at or above the role's budget
for the purpose of selecting new probes. A successful classifier
can subsequently supply proof wherever its exact total exposure,
gate count and error upper bound qualify. This finite search
leaves room for other schedules and adaptive choices.

Replay `closure.py replay --freeze-sha256 HASH` using the
[verification receipt](../../docs/results/2026/11-25/gate-likelihood-verification.json).
