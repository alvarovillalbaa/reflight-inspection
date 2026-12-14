# Pixel replication and image-plane normalization

Version: `ae07/pixel-replication/1.0.0`.

The [protocol](protocol.json) fixes a four-factor replication study of all 256
exposed test images. The [derivation](reference.md) separates length scaling from
the native three-pixel minimum component area. The original detector, model,
thresholds, packets, splits and negative study results remain immutable.

The [source binding](source-binding.json) and [freeze](freeze.json) precede the
first [study](results/study.json) and [separate audit](results/independent.json).
Source identity refusals and unavailable calibration remain scheduled rows.
Derived arrays exist in memory only. No source image or label is changed.

```sh
python3 -B -m unittest discover -s successors/pixel-replication-v1/tests
python3 -B successors/pixel-replication-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/pixel-replication-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

This is a digital representation sensitivity and authored normalization control,
not a new optical resolution, independent observation, qualified physical size,
calibrated detector improvement or inspection/maintenance authority. Source
export and fresh installation are separate, storage-gated checks.
