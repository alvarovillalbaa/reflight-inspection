# Reference-noise audit with complete protocol coverage

Use this checker for fresh audits of the frozen
[reference-noise study](../pod-affine-reference-noise-v1/README.md). It requires
the exact registered budget and gain pairs, the fixed-reference set in every
checkpoint, and an optimum witness. The existing independent audit then
checks the content of each witness against the original inputs.

```sh
python3.12 -B successors/pod-affine-reference-noise-audit-v1/verify_coverage.py \
  --freeze-sha256 deb3d40f06a71ac883f4515e40acbdb4701cb3570cce7b55509267da2b59fa88 \
  --study-sha256 d83b84ce38f795a7bf0c3408e160d1f44c04cd85e518e6963c0a1eb939482d49
```

The audit still requires locally available, byte-exact inputs from the
[parent receipt](../../docs/results/2026/12-03/pod-affine-reference-verification.json).
It reads the frozen source and outcome, prints a separate verification result,
and creates no new study observations.
