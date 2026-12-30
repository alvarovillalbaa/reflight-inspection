# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/reflight-inspection" && cd "$work/reflight-inspection"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/reflight-inspection/tree/ef832fe8d7410ecec7aedead03ce3d050cbcd33c) with tree `9d7a13ba4baee992a0d059c408b668568fb94799`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [docs/models/decisions/data-acquisition.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/models/decisions/data-acquisition.md) | [docs/decisions/data-acquisition.md](../../docs/decisions/data-acquisition.md) |
| [docs/references/acceptance.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/references/acceptance.md) | [successors/source-layout-v2/originals/docs/references/acceptance.md.snapshot](../../successors/source-layout-v2/originals/docs/references/acceptance.md.snapshot) |
| [docs/sources/00-portfolio-architecture.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/00-portfolio-architecture.md) | [docs/provenance/00-portfolio-architecture.md](../../docs/provenance/00-portfolio-architecture.md) |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/01-research-method.md) | [docs/provenance/01-research-method.md](../../docs/provenance/01-research-method.md) |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/02-interface-contracts.md) | [docs/provenance/02-interface-contracts.md](../../docs/provenance/02-interface-contracts.md) |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/03-execution-plan.md) | [docs/provenance/03-execution-plan.md](../../docs/provenance/03-execution-plan.md) |
| [docs/sources/04-decisions-and-assumptions.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/04-decisions-and-assumptions.md) | [docs/provenance/04-decisions-and-assumptions.md](../../docs/provenance/04-decisions-and-assumptions.md) |
| [docs/sources/AE-07-reflight-inspection.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/AE-07-reflight-inspection.md) | [docs/provenance/AE-07-reflight-inspection.md](../../docs/provenance/AE-07-reflight-inspection.md) |
| [docs/sources/source-register.json](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/source-register.json) | [docs/provenance/source-register.json](../../docs/provenance/source-register.json) |
| [reports/thesis.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/reports/thesis.md) | [successors/source-layout-v2/originals/reports/thesis.md.snapshot](../../successors/source-layout-v2/originals/reports/thesis.md.snapshot) |
