# Reflight inspection evidence workbench

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Last updated: 2026-11-05

AE-07 is an offline Python workbench for component-bound image/telemetry ingestion,
transparent anomaly triage, uncertainty referrals and immutable inspection
packets. Its included research uses authored motor-cover surrogate images and
telemetry, with five matched comparators. It recommends investigation or review;
it cannot authorize maintenance release or flight.

No installation or runtime dependencies are required (CPython 3.11–3.14).
From the repository root:

```sh
PYTHONPATH=src python3 -m reflight_inspection --root . --case examples/case-v2.json --model results/main-v2/model.json --output /tmp/ae07-packet.json
python3 -m unittest discover -s tests/unit
python3 scripts/replay_original.py
python3 scripts/study.py replay main-v2
python3 scripts/analyze.py main-v2 --check
python3 scripts/deliver.py --check
python3 scripts/export_v2.py --check
python3 scripts/verify.py
python3 scripts/splits.py pilot threshold calibration test
python3 scripts/source_export_v2.py
```

The CLI example is deliberately incomplete: its packet preserves occlusion and
missing coverage. `--root` confines referenced image/telemetry files. Only ASCII
P2 PGM is supported; convert other formats outside this workbench and preserve
original provenance in your own approved process. JSON case metadata includes
asset/component/configuration/material, image acquisition and calibration,
telemetry units/timestamps, causal service/replacement history, procedure
reference and ground-truth uncertainty. A template packet links every finding
to an image region/hash. Missing scale yields no physical size estimate.

[Method](docs/references/method.md) defines scores, comparators, matching,
denominators, calibration and confidence intervals. [Data decision](docs/models/decisions/data-acquisition.md)
records the pre-model public-data audit and the synthetic boundary.
[Acceptance](docs/references/acceptance.md) maps every spec gate and backlog item.
[Thesis](reports/thesis.md), [detector card](model_cards/detector-v2.json),
[evidence card](data_cards/synthetic-v2.json) and [counterexamples](reports/main-v2/counterexamples.json)
are the standalone delivery. [Integration](docs/references/integration.md)
describes the file boundary for an existing maintenance evidence workflow.

Frozen protocols and exact source/input bindings live in `experiments/`.
`results/` retains all attempts and compressed full packets; `reports/` separates
detection, calibration, referrals and packet completeness. FND-01 envelopes in
`results/contracts-v2/` can be consumed by AI-01/02/03 without importing a sibling.
Run `scripts/check_contracts.py --contracts-repo PATH` with an existing FND-01
validator environment; this optional validation dependency is not installed here.

The synthetic benchmark does not establish physical defect detection, POD/a90/95,
human time savings, production suitability or aviation approval. A qualified
reviewer study and representative specimen campaign are separate future work.
No providers, hardware, databases or purchased compute are used. Storage Guard
precluded fresh installation; source-export evidence is identified separately.

Version 0.1.1 uses `ae07-main-v2`, correcting a localization/packet error in v1:
unflagged region proposals no longer count as emitted findings. Original code,
pilot/main ledgers, packets and analyses remain reproducible through the bounded
`source-v1.tar.gz` snapshot. V2 reuses the same test evidence and all thresholds;
it is a corrected replay, not an independent confirmation. The candidate fails
the 95% sensitivity target; it is not promoted as a useful detector.

Use CPython 3.14 for byte-identical analysis reproduction. Python 3.11 reproduced
the full ledger exactly but differed in a few analysis floating-point fields;
the failed strict check is preserved in the verification evidence. Original
`export.py`/`source_export.py` are retained source-bound tooling; use the `_v2`
commands above, which isolate corrected exports under `results/contracts-v2/`.
