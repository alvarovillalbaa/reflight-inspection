# Aggregate delivery-delay budgets for GFRP evidence

The two archived repeat calendars and the joint deterioration-rate
predicate stay fixed. Each attempted acquisition has a nonnegative integer
delay in loading cycles, independently of whether it returns an image or a
loss flag. The sum of delays over attempted acquisitions is bounded.
Compare at most one, two or any number of positive delays. Flags arriving at
a cutoff are visible at that cutoff. The final deadline is the eighth
opportunity plus a declared wait on each repeat's own calendar.

For a fixed acquisition mask, consider each maximal retained image mask
that fails the evidence predicate. All attempted images outside it must be
lost or late. On a given calendar their costs to be late are the ages at
the eighth opportunity plus one, plus the deadline wait. The least-cost
failure spends available losses on the most expensive omissions and
assigns the remaining omissions their first late cycle. Delaying a loss
flag cannot reduce this cost. The minimum over masks and calendars is the
lower envelope of integer lines in the wait. The capture records these
lines with literal loss and late-image witnesses for every fixed schedule.

A schedule succeeds for a given aggregate budget exactly when its least
failure cost exceeds the budget. Inverting each integer line gives the
first guaranteed wait for any budget. If all eight attempts fail, every
causal policy also fails against that same scenario by monotonicity of the
evidence predicate. If the best fixed schedule matches the inherited
immediate-feedback minimum, the adaptive minimum follows directly.

Otherwise compute exact causal optima at the registered deadline and
aggregate budgets. Condition on the archived calendar, but hide its
identity from the policy. For each acquisition, retain the smallest delay
in each class distinguished by later acquisition cutoffs and the final
deadline. Any allowed world maps to one of these worlds with the same
observable flags and usable images while reducing both delay budgets.
Restrict all unattempted ordinals to zero delay and success when extending
a realized history to a complete world. This establishes equivalence
between the capped world list and bounds on realized attempts. The policy
sees only the current ordinal and returned statuses at the decision
cutoffs, including success, loss or pending for each earlier attempt. It
does not observe exact receipt timestamps. The independent Boolean
feasibility audit checks both the claimed count and one less.

This is a deterministic guarantee on the two archived repeats. Live
delivery behavior, elapsed wall time, analysis and human review latency,
and physical transfer require separate evidence.
