# First definitive errors with the Boolean-label correction

Version 1.0.1 corrects the class assignment in the nominal
site-specific workload and the independent literal audit. The
source's flaw flag is a Boolean. The first capture, audit refusal
and exact scope of the correction are pinned in the
[deviation](deviation.json). The [first protocol](../pod-first-definitive-error-v1/README.md)
contains the derivation of the exact radius and the unchanged
panel and decision rules.

The corrected study requires every first-error threshold and
attaining witness to match the first capture. The shared-erasure
workload and the whole-panel site-specific totals must also match.
The correction makes the clean and flawed site-specific counts
agree with the original specimen labels.

```sh
python3.12 -B successors/pod-first-definitive-error-v1.0.1/run_first_error.py replay --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
python3.12 -B successors/pod-first-definitive-error-v1.0.1/run_first_error.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
