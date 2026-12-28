# First definitive errors under calibration shifts and erasures

The [outage-diversity study](../pod-outage-diversity-v1/README.md)
counts specimens sent to review with two shifted channels. This
successor asks how large the shift must be before any definitive
decision can disagree with the simulated labels. It keeps both
thresholds and the original joint rule. A separate agreement-only
rule issues a definitive call only when both branches agree.

With the number of missing readings fixed, each of the four rules
is monotone in the two observed vote tallies. Any wrong definitive
positive survives moving all affected channels to the positive end
of the same radius. A wrong definitive negative survives the
corresponding negative shift. For each specimen the calculation
records the least radius needed to reach every pair of vote tallies
at a fixed number of missing and shifted channels. A specimen's
attaining offset vector and erasure mask can be applied across the
full panel, so the first-error bound is exact for shared and
specimen-specific masks.

Labels select the scored error direction and enter no decision
rule. This calculation measures a finite-panel threshold under
authored faults. Zero-bias referral workload is checked separately.

```sh
python3.12 -B successors/pod-first-definitive-error-v1/run_first_error.py replay --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
python3.12 -B successors/pod-first-definitive-error-v1/run_first_error.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
