# Identity-bound inspection v1

Last updated: 2026-11-16

`ae07-identity-bound/1.0.0` refuses telemetry from an unknown or different
component/configuration before any target-component features, probabilities or
inspection findings are generated. This is an additive admission correction;
the frozen detector, thresholds, calibration, score fusion and first negative
study results remain unchanged.

The original loader records `telemetry_configuration` as missing when either
identity differs, but still feeds those samples into the detector. The
[retained T2 counterexample](results/counterexample.json) shows why a missing-field
flag is insufficient: a flat target image and normal target telemetry yield a
telemetry score of 0, unflagged output and probability 0.0667. Substituting a
foreign component's authored 490 K/90 m/s² sample yields score 1, a flagged
target and probability 0.5714 while `calibration_applicable` remains true.
The successor rejects both foreign-component and foreign-configuration cases
before `predict` runs. These values are synthetic bookkeeping, not physical
thermal/vibration measurements or defect evidence.

`identity_bound.load_case(root, case)` first verifies source, telemetry bytes and
nonempty exact component/configuration identities, then uses the unchanged
loader. Missing telemetry remains missing and requires review. No identity is
inferred from a filename, score, acquisition similarity or specimen label.
The second original ingestion hash check also rejects a changed file rather
than accepting different bytes between preflight and feature loading.

`identity_bound.inspect(root, case, model, arm)` emits a versioned envelope with
case, model and source hashes plus the original grounded packet.
`identity_bound.verify(...)` regenerates it from the bound inputs and refuses
changed model/case/packet claims. For matched evidence all five comparator
predictions and packets retain their existing behavior. Future telemetry and
maintenance events remain excluded by the original cutoff; private label content
does not enter inference. The reported identity match is a consistency check on
supplied records, not independent proof of physical asset identity or data rights.

From the repository root:

```sh
PYTHONPATH=src:successors/identity-bound-v1 python3.14 -B -m unittest discover -s successors/identity-bound-v1/tests
PYTHONPATH=src:successors/identity-bound-v1 python3.14 -B successors/identity-bound-v1/diagnose.py --check successors/identity-bound-v1/results/counterexample.json
PYTHONPATH=src:successors/identity-bound-v1 python3.14 -B successors/identity-bound-v1/assess.py --root . --case examples/case-v2.json --model results/main-v2/model.json --check successors/identity-bound-v1/results/example.json
python3.14 -B successors/identity-bound-v1/verify_export.py
```

The CLI emits to stdout or uses an exclusive `--output NEW.json` write. The
[retained example](results/example.json) preserves the deliberately incomplete
case. The [verification receipt](../../docs/results/2026/11-16/identity-bound-v1-verification.json)
records nine successor tests, original checks and a small gitless export with
socket/DNS denial. This is a post-outcome implementation correction, not a new
independent specimen campaign or a retuned detection study. New code/tests are
outside the original freeze-discovery paths.

The original public API remains available for historical replay; callers must
select this successor to receive strict telemetry identity admission. The
packet remains advisory: no whole-component clearance, maintenance release,
real-defect sensitivity, qualified reviewer result, material validation or
human time saving is established. No dependency/environment installation,
physical operation, provider, commit or publication is part of this change.
