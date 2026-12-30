# AE-07 replay verification · 30 December 2026

The [v2 study](../../../../successors/source-layout-v2/README.md) recovered all 1,635 entries in [the published revision](https://github.com/alvarovillalbaa/reflight-inspection/tree/ef832fe8d7410ecec7aedead03ce3d050cbcd33c). An independent comparison checked the path set and every Git blob against the export. The [observations](../../../../successors/source-layout-v2/results/study.json) report zero mismatches. All five [negative controls](../../../../successors/source-layout-v2/test_controls.py) and 26 project unit tests passed.

The v2 network-denied source export passed all nine commands, including the retained original replay, main-v2, analysis and verification.

Use the [replay guide](../../../runbooks/frozen-replay.md) to reproduce the export. These checks cover the published software and synthetic evidence. The [study limitations](../../../../GAPS.md) still apply.
