# Unresolved inspection sites under mixed missing readings

The [calibration study](../pod-differential-bias-v1/README.md)
applies one omission mask to every site. This successor adds
a budget for individual missing readings on top of a shared
mask. Each site still has at most two missing readings. Two
channels can shift independently in signal units, with the
same shift at every site and the same frozen quorum rules.
[NASA/TM-20220013822, Appendix B](https://ntrs.nasa.gov/citations/20220013822)

With observed positive tally `v`, shared missing count `m`
and quorum `q`, the possible total is the integer interval
from `v` through `v+m`. An interval that crosses the decision
threshold leaves the site unresolved. Additional erasures can
only widen this interval. If the site gives a definite positive,
erase `v-q+1` positive votes to make it unresolved. If it gives
a definite negative, erase `q-v-m` negative votes. Discard costs
above the remaining per-site allowance. For one fixed panel,
these costs are independent across sites. The largest unresolved
count is attained by spending on the least expensive sites first.

The production solver groups panels by counts of sites with
cost zero, one or two. It retains each reachable histogram's
least calibration radius and a concrete panel assignment. It
then computes every local-budget boundary and one literal
erasure witness at each registered budget. The audit reconstructs
the vote counts with padded integers, computes the least local
cost to reach each workload, and checks witness cells and
held-out thresholds independently. Separate whole-panel and
flawed-site maxima can use different assignments.

Unknown votes determine which cases the rule refers for review.
The analysis uses the simulated truth labels only to report
the flawed stratum and check definitive mistakes. The outputs
are deterministic stress bounds conditional on the worked
example and omission model.
