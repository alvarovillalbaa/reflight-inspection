# Projected area growth under one camera trajectory

Using all intermediate images leaves the growth interval unchanged
in **301 compatible cases** from the DEM_02 archive. This holds
when the same initial camera translation and fixed drift rate apply
to the entire observed prefix. All **49 issue-and-retreat** comparisons
give identical intervals when the intermediate images are added to
the fixed-rate catalogue.

The catalogue itself narrows **21 of 49 intervals** relative to the
continuous variable-drift pair comparison. All 21 occur at cycles
45,002, 61,002 and 310,002. By cycle 45,002 the two extreme rates
of ±2.5 mm per transition would move the camera more than the 10 mm
box width. Five registered rates remain. The narrower family cannot
advance the first positive cycle at any registered retreat allowance.

## First cycle with a positive lower bound

| Local retreat allowed per transition (mm) | Shared camera shift | Fixed-rate drift catalogue | Continuous bounded drift |
| ---: | ---: | ---: | ---: |
| 0 | 452 | 452 | 452 |
| 0.05 | 452 | 452 | 452 |
| 0.10 | 452 | 452 | 452 |
| 0.25 | 682 | 932 | 932 |
| 0.50 | 5,902 | 5,902 | 5,902 |
| 1.00 | 5,902 | 5,902 | 5,902 |
| 2.00 | 5,902 | 5,902 | 5,902 |

The baseline is cycle 163. With 0.25 mm retreat allowed, the
shared-shift result gives **0.733 mm²** at cycle 682. The catalogue
and continuous bounded-drift results give **9.765 mm²** at cycle
932. Relative to continuous bounded drift, the largest reduction
in interval width across the catalogue is **44.057 mm²** at
cycle 45,002. [Earlier scalar comparison](gfrp-prefix-area-findings.md) ·
[Exact results](../../../../successors/gfrp-joint-prefix-v1/results/study.json)

## Evidence exchange

AE-05 integrates the joint spatial tube over the full continuous
initial-shift interval for each fixed rate. Its separate auditor
checks 686 endpoint and joint outcomes and verifies 49 nominal
reference area changes. AE-07 verifies the joint payload and its
paired predecessor through their receipts, then reconstructs the
enclosure and earliest growth result using only the records
through each issue. It checks 1,204 shift witnesses against the
entire trajectory's box. The isolated consumer receives eight
producer JSON files. Raw optical profiles and reference areas
remain with AE-05.
[Producer method and bounds](../../../../../propulsion-durability/docs/results/2026/11-26/crack-front-joint-prefix-findings.md) ·
[Consumer protocol](../../../../successors/gfrp-joint-prefix-v1/protocol.json) ·
[Verification](gfrp-joint-prefix-verification.json)

These are conditional projected-area results on one GFRP
demonstrator. Estimated camera drift, calibrated optical detection
and general variable-drift geometry remain open.
[GFRP archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
