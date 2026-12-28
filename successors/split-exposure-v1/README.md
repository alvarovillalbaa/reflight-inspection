# Fixed-resource binary exposure splitting

Last updated: 2026-11-21

This additive AE-07 successor asks whether splitting a fixed reference exposure
into independent threshold-one gates recovers ideal raw-Poisson testing risk.
[Protocol](protocol.json) freezes576pairs,four exposures,three targets and six
gate counts. [Theory](reference.md) proves convergence and a finite sufficient
collision bound. [Source review](source-review.md) separates these conditional
claims from measured sensor or defect detection evidence.

The [findings](../../docs/results/2026/11-21/split-exposure-findings.md) own the
results. Primary [study](results/study.json),compressed [decision tape](results/decisions.json.gz)
and independent [audit](results/audit.json) retain every role. Inputs remain in
their original repositories and directories,with exact producer hashes.

Replay from the repository root using the explicit freeze/study/audit hashes
in the [owner receipt](../../docs/results/2026/11-21/split-exposure-verification.json):

```sh
python3 -B successors/split-exposure-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/split-exposure-v1/audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3 -B tools/analyze_split_exposure.py --check
python3 -B tools/check_split_exposure.py negative --check
```

Known pair/equal-prior classifier existence is not an implemented detector or
physical detection guarantee. Necessary and sufficient gate bounds need not
coincide;unresolved rows are retained. Native protocols and earlier negative
results remain unchanged. No physical operating authority is granted.
