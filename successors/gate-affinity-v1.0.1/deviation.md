# Exact integer input correction

Last updated: 2026-11-21

The original gate-affinity-v1 freeze remains immutable. Its first complete
capture attempt was refused by the strict positive-integer gate domain check
before any study report or decision tape was written. During a pre-freeze
documentation edit,JavaScript JSON serialization represented the intended
10^24gate count as `1e+24`. Python parsed that token as float rather than int.
The existing domain check correctly refused it;no tolerance or check is relaxed.

This successor writes all six intended gate counts as exact integer literals,
adds explicit integer-grid regression controls,and reuses the frozen original
kernel,study function and independent audit in place. The physical/mathematical
model,theory,source cohort,target errors,gate values and numerical tolerances
are unchanged. No source tree is copied. Wrapper code only supplies the corrected
protocol/version/output directory. Every original byte and failed receipt stays.

The original and corrected authored controls and failed first invocation are
exposed development evidence. The successor is frozen before the first successful
complete new matrix;it is not empirical holdout or external preregistration.
