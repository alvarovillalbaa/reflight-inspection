# Deadlines for usable GFRP inspection evidence

The acquisition policy and archive calibration follow the fixed-delay
study. A successful image counts toward the certificate only when it
arrives by the end of the eighth opportunity plus a waiting allowance.
An attempt's success flag and usable image arrive together. A lost
image yields a failure flag at the same fixed delay.

Two clocks govern the result. The fixed delay determines what earlier
flags can be observed at each decision. The remaining delay is the
fixed delay minus the post-acquisition wait. It determines which
successful images can be used at the deadline. The clock cutoffs are
exact pairwise gaps and exact gaps back from the eighth opportunity
respectively, computed on the two original specimen calendars.

The retained table gives the minimum worst-case attempts for every
pair of clock classes, drift regime and loss budget. Nonpositive
remaining delay delivers all successful attempts. For a fixed delay
and attempt limit, find the largest remaining-delay cutoff that fits
the limit. The minimum waiting allowance is zero or the excess of
the fixed delay over that cutoff, whichever is larger. The best
predetermined schedule is separately checked.

The independent audit reconstructs the joint rate predicate, checks
attempt-budget feasibility by enumerating observable histories and
verifies each retained policy against terminal arrivals. Run
`run_deadline.py seal`, then use its method digest for `capture`.
The `replay` and `audit` actions also require the study digest.
