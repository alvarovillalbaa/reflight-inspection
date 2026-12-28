# Analytic optical blur and pixel-area sampling

Read [inputs](inputs.json), [protocol](protocol.json), [derivation](reference.md),
[source bindings](source-binding.json) and
[findings](../../docs/results/2026/11-19/area-sampling-findings.md).
The new rasters are in-memory analytic fixtures. No original image, label,
split, detector, threshold, packet or result is changed.

From this directory, use actual pins from the
[verification receipt](../../docs/results/2026/11-19/area-sampling-verification.json):

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

Pixel-pitch geometry is a forward-model parameter, not a physical crack label.
Image equality and score diagnostics do not qualify detection, crack width,
optical resolution, physical calibration or operating authority.
