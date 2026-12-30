# Working in reflight-inspection

Last updated: 2026-11-05

Implement AE-07 only. Read README.md, docs/references/method.md and the frozen
experiment protocol before changing research logic. Python standard library,
offline only. No operational inspection, flight clearance, hardware or providers.
Preserve frozen protocols, source bindings, images and ledgers; corrections need a
new version. Synthetic labels and review units are not physical ground truth or
human time measurements. Never import labels into detection or packet generation.

Required checks: T2 unit fixtures, specimen/campaign/duplicate split audits,
pilot/main replay, analysis --check, FND-01 interchange, packet grounding/tamper
checks, gitless network-denied export and git diff --check. No installations or
large builds while Storage Guard fails. Evidence belongs in docs/results/.

Current study is main-v2; current interchange is results/contracts-v2. Use
scripts/export_v2.py and scripts/source_export_v2.py. Original v1 source and
tooling are frozen provenance, replayed only with scripts/replay_original.py.
Do not change numerical thresholds to improve the retained negative result.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
