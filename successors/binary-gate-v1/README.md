# Saturated binary gates on the retained image pairs

Last updated: 2026-11-21

This additive successor studies one bit per pixel per independent gate,
registering whether at least one photon arrives. It retains every Gaussian
pair and bounds equal-prior error uniformly over all fixed exposures,including
different exposures by pixel/gate. The result is a necessary gate budget;
crossing it supplies no detector or attainability guarantee.

Read the [protocol](protocol.json),[derivation](reference.md),
[source review](source-review.json),[source binding](source-binding.json)
and [freeze](freeze.json). The [study](results/study.json) and
[audit](results/audit.json) retain every role and threshold certificate.
The audit shares source axes and theory while checking arithmetic separately.

```sh
python3 -B -m unittest discover -s successors/binary-gate-v1/tests/unit
python3 -B successors/binary-gate-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python3 -B successors/binary-gate-v1/audit.py replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

See [findings](../../docs/results/2026/11-21/binary-gate-findings.md).
No physical sensor,time,photon budget,width,POD,native detector or operating
authority is validated. All preceding studies and negative outcomes remain.
