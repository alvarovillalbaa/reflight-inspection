# Camera-outage limits for the two 40 N·m GFRP repeats

The fixed plan using images **1, 2, 3, 4, 5, 7 and 8** matches all
eight images over the entire modeled camera-drift range, for one
blackout and for two blackouts. It is the only seven-image plan
that matches both comparisons throughout the range. The surviving
images must certify an ordered growth contrast strictly greater
than 10 mm² per 100,000 loading cycles in both archived repeats.
[GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Parent image-rate study](../11-27/gfrp-continuous-cadence-findings.md)

| Equivalent bow drift bound, mm per 100,000 cycles | First failing duration with one blackout | First failing total duration with up to two blackouts |
| --- | ---: | ---: |
| From zero to the first break | 140,000 cycles | 40,000 cycles |
| First to second break | 41,000 cycles | 0 cycles |
| Second to third break | 40,000 cycles | 0 cycles |
| Third break through independent bow | 15,573 cycles | 0 cycles |

The three breaks are approximately **0.186144943**, **1.253003087**
and **4.193142198**. A new row applies at its exact left breakpoint.
The guarantee requires total blackout duration strictly below the
table entry. A zero entry means that losing only the images at
the two blackout points can already reach the failure criterion.
[Exact steps and witnesses](../../../../successors/gfrp-camera-outage-v1/results/study.json)

At independent bow, the first failing single blackout covers
cycles **475,005–490,578** in DEM_04. It removes images 4 and 5.
At the first drift break, the two-point witness removes images
1 and 2 in DEM_03 at cycles **10,010 and 51,010**. At zero drift,
five scheduled images can match the eight-image single-blackout
limit of 140,000 cycles. Seven are needed to match the two-blackout
limit of 40,000 cycles. At drift 4, six images give a 40,000-cycle
first failure with one blackout. At drift 5, no six-image plan covers even one
arbitrarily placed missing image and seven recover the 15,573-cycle
boundary.

The independent audit checked 18,112 minimum loss spans, 2,425
fixed-plan drift onsets and 286 optimal-plan onsets. All 512
zero-duration controls reproduce the target crossings of the
inherited individual-loss curves. The result uses measured loading-cycle
coordinates with modeled image loss and registration uncertainty.
Actual camera failures and prospective timing on other specimens
remain open.
[Method](../../../../successors/gfrp-camera-outage-v1/README.md) ·
[Verification](gfrp-camera-outage-verification.json)

## Replay from the owner repository

```sh
study=successors/gfrp-camera-outage-v1
freeze=6ff5ff683bd83cbfa04ffe41cfa46d06e8d2b401d046f974895dc79f68d89d66
capture=10f4a42cf5d9fe17204bbbe87a8d335de62dd47a311da2855ee45dad6ced4c73
python3.11 -B "$study/run_outages.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/audit_outages.py" --freeze-sha256 "$freeze" --study-sha256 "$capture"
```
