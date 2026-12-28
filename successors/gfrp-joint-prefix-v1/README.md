# Joint optical growth evidence on observed prefixes

This read-only successor binds the AE-05 joint-front payload and
matches the earlier [pairwise comparison](../gfrp-prefix-area-v1/README.md).
Every result uses observations through its own issue cycle.

For the finite catalogue of drift rates, the interval covers every
rate compatible with that prefix and a continuous common starting
translation. The broader variable-drift comparison remains visible.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_joint_prefix.py replay --freeze-sha256 <pin-from-verification>
python3.12 -B audit_joint_prefix.py --freeze-sha256 <pin-from-verification>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/gfrp-joint-prefix-findings.md) · [Verification](../../docs/results/2026/11-26/gfrp-joint-prefix-verification.json)
