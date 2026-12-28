# Intermediate images and projected GFRP area growth

Adding intermediate measurements leaves all **147 initial-to-issue
intervals** unchanged for the nominal DEM_02 sequence at 50 N·m.
The direct pair, the best forward chain and full scalar closure
certify positive growth at the same checkpoint in every registered
condition. Each issue uses only the images observed by that cycle.
[AE-05 pair-bound producer](../../../../../propulsion-durability/successors/crack-front-pair-bounds-v1/README.md) ·
[Published GFRP archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

## First checkpoint with certified growth from cycle 163

| Allowed retreat per transition | Independent shifts | Bounded drift | Shared shift |
| ---: | ---: | ---: | ---: |
| 0 mm | 682 | 452 | 452 |
| 0.05 mm | 932 | 452 | 452 |
| 0.10 mm | 932 | 452 | 452 |
| 0.25 mm | 5,902 | 932 | 682 |
| 0.50 mm | 5,902 | 5,902 | 5,902 |
| 1.00 mm | 5,902 | 5,902 | 5,902 |
| 2.00 mm | 5,902 | 5,902 | 5,902 |

At the 0.25 mm allowance, the first positive lower bounds are
0.733 mm² at cycle 682 with shared shift, 9.765 mm² at cycle
932 with bounded drift, and 1,094.669 mm² at cycle 5,902 with
independent shifts. The comparison uses a fixed 145 mm observed
span, ±0.25 mm axial error and ±5 mm camera translation. The
bounded-drift model permits at most 2.5 mm change per transition.

## Evidence exchange

The producer independently checks all 28 image pairs and 588
intervals against the archived areas. The consumer binds the
producer receipt, payload, freeze and first-attempt marker,
then checks the version, units, specimen and cadence of the
observed checkpoints. Its isolated replay receives those four
JSON files from AE-05. AE-05 retains raw profiles and reference
areas with the source archive.

The consumer's separate graph audit certifies both endpoints and
294 path witnesses. It rejects a witness containing a later image,
along with altered payloads and incompatible specimen, unit or
drift metadata. Both successor studies reproduce byte for byte
without network or source-tree writes.
[Consumer protocol](../../../../successors/gfrp-prefix-area-v1/protocol.json) ·
[Results](../../../../successors/gfrp-prefix-area-v1/results/study.json) ·
[Verification](gfrp-prefix-area-verification.json)

The result is a scalar consistency test on one measured
demonstrator and its nominal reports. Joint front geometry,
calibrated detection performance, between-checkpoint behavior
and operational inspection remain outside the evidence.
