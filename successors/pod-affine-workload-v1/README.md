# Review workload under affine calibration error

This successor reuses the 80 simulated specimens, ten channels, two fitted
thresholds per specimen fold and four decision rules from the verified affine
first-error study. Two channels are missing across the entire panel. Up to two
or three of the available channels may each have their own fixed gain and
offset, so all 80 readings of a channel use the same calibration. The gain
halfwidths are 0%, 3%, 5% and 15%. Offsets are bounded by ±50 printed signal units
throughout. The 3% and 5% checkpoints bracket the previous first joint miss,
and 15% exceeds the previous first consensus miss. Every interval is closed.
Voting uses the inherited strict comparison of the transformed signal to the
threshold. Labels enter only the scoring of the frozen calls.

Each threshold draws a line in the gain–offset plane. Between consecutive
gain events where two lines cross or a line meets an offset bound, their
ordering is constant. Sweeping the offset at those gain events and between
them enumerates every attainable pair of vote masks for a channel. Each pair
is retained at its first admissible checkpoint. Selecting exactly the budget
of available channels and allowing identity votes also covers smaller affected
sets. The panel reducer takes separate maxima for total reviews, flawed reviews,
false negatives and false positives. Their witnesses can be different panels.
The verification uses an independent sweep along line segments and packed
per-specimen vote counts, then reads each maximum's calibration back through
literal comparisons.

These are deterministic extrema on one exposed simulated panel. Referral counts
stand for sites routed to review. The study measures neither physical defect
detection performance nor human review time.
