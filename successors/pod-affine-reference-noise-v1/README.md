# Reference readout error and the first referral

This successor keeps the same 80 simulated specimens, thresholds, two shared
omissions and sparse affine calibration model. Each present channel takes one
reference reading of a known signal `r`. Its reference readout can now have an
independent additive error within `[-E, E]`, including on a healthy channel.
The specimen readouts have the registered affine calibration alone. The goal
is the first possible referral under this uncertainty set, including whether
the boundary is attained. The study also varies `r` continuously from 200 to
240 signal units to maximize that first-referral halfwidth.

## Common observations from two possible nominal readings

Write a specimen reading as `(1+g)*x+b` and the reference reading as
`(1+g)*r+b+e`. Two explanations of the same received pair have gains `g,g'`,
offsets `b,b'` and reference errors `e,e'`. The received pair agrees precisely
when their centered signals agree after removing the reference errors and
`b-b' = -r*(g-g')-(e-e')`. If both channels are healthy, equality requires
`x=x'`. Otherwise let `a,c` indicate whether the true and alternative channels
count as affected. Over the registered strip the offset relation is feasible
for all allowed gains and error differences, because `r*G+2E <= B`. Here `G`
and `B` are the gain and offset halfwidths. The strip ends at seven signal
units of reference error. It includes all four gain bounds and all registered
reference levels.

For a nominal supporting reading `x` and threshold `t`, the greatest possible
loss of vote margin is `a*G*abs(x-r)+c*G*abs(t-r)+2E`. A positive vote can
disappear at equality. A negative vote becomes positive only beyond equality.
Up to two omissions remove supporting readings. The remaining vote loss must
fit within the true and alternative fault budgets separately. A bottleneck
dynamic program finds the smallest reference-error halfwidth at which this can
happen. Losing either arm's unanimous decision is enough for referral. The
result is exact for first referral across the shared panel because one
counterexample site provides one fixed calibration and reference observation
per present channel. Those calibrations extend to the other sites.

The costs are continuous piecewise-affine functions of reference placement.
Their order is fixed between the knots and intersections. On such an interval
the numeric first-referral threshold is affine, so the global numeric maximum
occurs at an event endpoint. Exact comparisons retain strict boundary status.
An independent audit enumerates affordable flip assignments and covers the
design interval with their sublevel sets. It reconstructs a pair of identical
received observations from each recorded counterexample. Labels only score
which kind of specimen would be referred.

These are deterministic thresholds under the stated model. Physical readout
accuracy, reference input error, time-dependent calibration and human review
remain unmeasured.
