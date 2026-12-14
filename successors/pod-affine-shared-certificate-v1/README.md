# Exact shared-calibration referral workload

This successor reopens the 80 simulated specimens and the label-blind
certificate from `pod-affine-certificate-v1`. Two channels are missing across
the entire panel. Up to two or three of the remaining channels each have
an independently chosen gain error and offset, held fixed across specimens.
The calibration budget also governs what the certificate may infer from one
site. The four registered gain halfwidths are 0%, 3%, 5% and 15%. The offset
halfwidth is 50 printed signal units. Every calibration interval is closed.

For a complete-panel nominal decision, each vote branch needs a specified
number of supporting votes. For a positive decision these are readings
strictly above a threshold. For a negative decision they are readings at or
below it. With observed readings, a supporting vote is protected if no
one-channel calibration in the box can reverse it. Let `A` count supporting
votes among present channels and `P` count protected votes. With up to `k`
affected channels at inference, the exact minimum possible support is
`max(P, A-k)`. Lost channels contribute zero to this minimum. Both branches
must meet their support requirements. The direction is obtained from the
frozen complete-data rule when scoring this panel. The runtime certificate
uses only the received readings. Labels score outcomes.

Because all source signals are positive, the two diagonal corners of each
forward calibration rectangle bound every delivered reading. Simultaneously
raising the readings can only increase referrals on complete-data negatives.
Simultaneously lowering them can only increase referrals on complete-data
positives. For a fixed affected-channel set and omission pair, their separate
maxima are attained at the corresponding corners. Their sum bounds total
referrals. It may require incompatible calibration assignments.

For sets where this bound leaves the total maximum unresolved, an exact
line-arrangement sweep gives every attainable vote profile for each affected
channel. Threshold equality stays on the no-vote side for a positive vote.
The product of profile sets is searched with an upper bound obtained by
taking a separate minimum per site and vote over the remaining profiles.
Partitioning a finite profile set preserves coverage. Every published maximum
has a literal admissible calibration witness.

The audit generates profiles by probing threshold-line segments and checks
workload with complementary deficit counts. Its search partitions profiles
using a different order. It reads all published witnesses back through the
preceding per-site certificate on exact rational delivered readings. This
study gives deterministic simulated referral counts. It supplies no physical
calibration distribution, probability of detection or human review time.
