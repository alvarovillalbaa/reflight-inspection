# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/reflight-inspection/tree/ef832fe8d7410ecec7aedead03ce3d050cbcd33c) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the 10 files below byte-identical at their registered paths. For example, [this study record](../../successors/binary-gate-v1/source-binding.json) pins [docs/sources/source-register.json](../../docs/sources/source-register.json). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [docs/models/decisions/data-acquisition.md](../../docs/models/decisions/data-acquisition.md)
- [docs/references/acceptance.md](../../docs/references/acceptance.md)
- [docs/sources/00-portfolio-architecture.md](../../docs/sources/00-portfolio-architecture.md)
- [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md)
- [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md)
- [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md)
- [docs/sources/04-decisions-and-assumptions.md](../../docs/sources/04-decisions-and-assumptions.md)
- [docs/sources/AE-07-reflight-inspection.md](../../docs/sources/AE-07-reflight-inspection.md)
- [docs/sources/source-register.json](../../docs/sources/source-register.json)
- [reports/thesis.md](../../reports/thesis.md)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/reflight-inspection/archive/ef832fe8d7410ecec7aedead03ce3d050cbcd33c.tar.gz).

~~~sh
set -eo pipefail
revision=ef832fe8d7410ecec7aedead03ce3d050cbcd33c
test "$(git rev-parse "$revision^{tree}")" = "9d7a13ba4baee992a0d059c408b668568fb94799"
stage=$(mktemp -d)
git archive --format=tar --prefix=reflight-inspection/ "$revision" | tar -xf - -C "$stage"
cd "$stage/reflight-inspection"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 1,635 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/models/decisions/data-acquisition.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/models/decisions/data-acquisition.md) | [docs/models/decisions/data-acquisition.md](../../docs/models/decisions/data-acquisition.md) | b23517165d2904e6f81a0e328397e703dbb9301b6f83b45d9ab2a445efc30313 |
| [docs/sources/00-portfolio-architecture.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/00-portfolio-architecture.md) | [docs/sources/00-portfolio-architecture.md](../../docs/sources/00-portfolio-architecture.md) | 3c79b0a4d580bace246c7db63966c065fb0a7d6c00088673fd5c8b7f83bfe9d8 |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/01-research-method.md) | [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md) | 4b81599ed7548e9200e8efd3319737c00a8a6ad8f9478b28cfb0787c1cd59d8e |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/02-interface-contracts.md) | [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md) | 0f63455ea2dc622dcb3ea37f90b3dc419acb79120f09c9a920577dc908d68499 |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/03-execution-plan.md) | [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md) | 53847ec5dfab0ce285f18b45ec6d4ddf0dfa150ff4a448a9abf910d7a1d08945 |
| [docs/sources/04-decisions-and-assumptions.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/04-decisions-and-assumptions.md) | [docs/sources/04-decisions-and-assumptions.md](../../docs/sources/04-decisions-and-assumptions.md) | c5c77633caeb37dd08b634dbc6995ed200e6d2405234691d02e07e5b97c2ec55 |
| [docs/sources/AE-07-reflight-inspection.md](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/AE-07-reflight-inspection.md) | [docs/sources/AE-07-reflight-inspection.md](../../docs/sources/AE-07-reflight-inspection.md) | 2b58b634a89d067244d6ac18815d4fe994fb02e7b72c7237a071394c3498b46c |
| [docs/sources/source-register.json](https://github.com/alvarovillalbaa/reflight-inspection/blob/ef832fe8d7410ecec7aedead03ce3d050cbcd33c/docs/sources/source-register.json) | [docs/sources/source-register.json](../../docs/sources/source-register.json) | 4ff4552d4d3cc87b0ae8edb15df9befaf3740507c247af1fae0b745081a60754 |
