# Gaussian blur,unknown transverse variance and finite digital information

Last updated: 2026-11-19

This successor tests the three exposed equal-flux width/contrast pairs under
infinite-tail Gaussian image formation. It retains all source lengths,phases
and orientations. Fixed blur and an authored transverse-variance match produce
576 images,192 triples and576 pair comparisons. No camera image or defect
label is acquired or changed. Read [protocol](protocol.json),
[derivation](reference.md),[source review](source-review.json),
[source binding](source-binding.json) and [freeze](freeze.json).

The [first report](results/study.json) stores axis enclosures and hashes,
quantization ambiguity,cropped/lost flux,pair separations and bounded-error
decisions. The [audit](results/audit.json) uses separate Gaussian exp/integral
series and finer rational bounds. Both share the mathematical Gaussian model;
they are not independent camera observations or a formal proof checker.
See [findings](../../docs/results/2026/11-19/gaussian-sampling-findings.md).

```sh
python3 -B -m unittest discover -s successors/gaussian-sampling-v1/tests/unit
python3 -B successors/gaussian-sampling-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python3 -B successors/gaussian-sampling-v1/audit.py replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

All images are bounded in-memory numerical fixtures;no new raster files,
native features,thresholds,labels,packets or calibrated probabilities are
produced. Ideal moments are model quantities,not width estimates from sampled
pixels. Error budgets are deterministic authored sensitivity boxes,not
validated photon/read noise or confidence coverage. Optical response,physical
scale,material geometry and real defect detection remain uncalibrated.
