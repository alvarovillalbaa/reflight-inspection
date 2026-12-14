# Adaptive GFRP acquisition with delayed return flags

The [adaptive cadence study](../gfrp-adaptive-cadence-v1/README.md)
lets the next acquisition depend on earlier successes and losses
with immediate feedback. This successor adds a fixed delay in
loading cycles to every flag and retains both measured cycle
calendars. Before each acquisition decision, a flag is available
when the measured cycle gap is at least the delay. Either a
success or a loss is reported at that time. The policy sees the
ordinal and flags. Different calendars can yield different
observation histories, including different arrival patterns.

The same success rule applies on either specimen. A retained
mask must certify growth contrast strictly above 10 mm² per
100,000 cycles on both archived GFRP repeats. The deadline
limits acquisitions. Pending images can arrive after the final
opportunity. A policy can stop acquiring when every retained
mask still possible from its observation history will suffice.

A possible world is one of the two measured calendars and a
loss mask with up to the registered loss count. A fixed mask
roster covers every admissible response history because the
policy is deterministic. At a decision, all worlds consistent
with the observed history share one action. Skips and attempts
lead to a partition by visible received and missing flags.
Backward induction minimizes the worst branch cost in attempts.
The independent audit instead checks Boolean reachability under
an integer attempt budget. It runs the saved tables through all
possible worlds and checks their actions agree whenever their
observations agree.

Arrival patterns are constant between the differences of
archive cycle coordinates. A finite latency interval includes
its right endpoint, since a flag due at the decision is already
visible. The first interval includes zero and the tail has no
observations before any later acquisition decision. Every
latency class is crossed with every inherited drift regime,
loss budget and acquisition deadline.
