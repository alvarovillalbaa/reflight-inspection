# Prefix-only bounds on archived GFRP area growth

The AE-05 pair-bound payload contains exact projected area
differences for one specimen and one common observed span. This
consumer binds its version, digest, specimen, units, cycle labels
and uncertainty model. It reads the payload as data. Reference
areas from the original archive are absent from the input.

For each issue cycle, keep only pairs whose later endpoint is
available by that cycle. If a pair says the area change lies in
[L,U], put an edge of weight L from earlier to later and an edge
of weight −U in the reverse direction. Each path weight is a
lower bound on the difference between its endpoints. The largest
weight from the first checkpoint to the issue gives the sharp
lower bound of the scalar difference constraints. The reverse
largest weight gives the negative upper bound. A positive cycle
means the scalar constraints are inconsistent and refuses the
comparison.

The study compares this interval with the direct pair and with
lower bounds that use only forward edges. It records the earliest
issue with a positive lower bound under each declared model.
The scalar relaxation avoids claiming that a single calibrated
camera trajectory or front geometry jointly attains the bounds.
The output is retrospective research evidence about this one
specimen and span.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_prefix.py replay --freeze-sha256 <pin>
python3.12 -B audit_prefix.py --freeze-sha256 <pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/gfrp-prefix-area-findings.md) · [Verification](../../docs/results/2026/11-26/gfrp-prefix-area-verification.json)
