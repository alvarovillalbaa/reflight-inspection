# First definitive errors under gain and offset uncertainty

The [offset-only study](../pod-first-definitive-error-v1.0.1/README.md)
fixes the first error under signed additive channel shifts.
Here each affected observed channel can also multiply its
original signal by a factor around one, with a nonnegative
multiplier. The additive halfwidth is fixed separately at
0, 25 or 50 printed signal units. All other thresholds,
specimens, omission counts and vote rules are inherited.

All 800 original signals are positive. With a fixed erasure
mask, increasing the votes can only move a call toward
positive and decreasing them toward negative. For either
error direction it therefore suffices to use the signed
gain and additive extremes on the chosen channels. Every
channel has at most two vote transitions as the gain radius
grows. The false-positive transition respects the strict
vote threshold, while the false-negative transition can
occur at equality. All decisions use integer arithmetic
with one part per million resolution.

A dynamic programme combines affected, missing and unchanged
channels and records the least gain radius for each reached
pair of vote tallies. One panel-wide signed gain and offset
assignment supplies each attaining witness. The independent
audit obtains its transition radii by binary search, sweeps
all states and reads the source table separately. The
comparison uses the printed signal zero and the original
simulated panel. It does not estimate an instrument gain or
observed probability of detection.
