# Delivery latency sets an exact limit on adaptive GFRP acquisition

With one potentially lost image and independent registration bow,
the best adaptive policy needs **five attempts** with a fixed, known
return delay through **15,356 loading cycles**. It needs six for
delays above 15,356 through 40,000 cycles, and seven for delays
above 40,000 cycles. The best predetermined schedule uses seven.
The eight acquisition opportunities come from the two archived
40 N·m GFRP repeats. The deadline is for acquisition, with
outstanding feedback allowed to arrive afterwards.
[Method](../../../../successors/gfrp-feedback-latency-v1/README.md) ·
[Immediate-feedback comparison](gfrp-adaptive-cadence-findings.md)

| Bow and loss allowance | Minimum worst-case adaptive attempts by the eighth opportunity | Predetermined attempts |
|---|---|---:|
| Independent bow, one loss | Five through 15,356 cycles, six above 15,356 through 40,000, seven above 40,000 | 7 |
| Zero drift, one loss | Four through 340,356 cycles, five above it | 5 |
| Zero drift, two losses | Six through 140,000 cycles, seven above it | 7 |

Flags due exactly at a decision are already visible. The 15,356-cycle
boundary is the gap from ordinal four to five in DEM_03. The
40,000-cycle boundary is the gap from ordinal one to two in DEM_04.
The policy uses the observed receipt history without a specimen
label. The two calendars can deliver different flags by a given
ordinal. The shortest feasible acquisition horizon under independent
bow and one loss remains the eighth opportunity throughout.
[Exact latency intervals and attaining action tables](../../../../successors/gfrp-feedback-latency-v1/results/study.json)

Across all 14 drift regimes, three loss budgets and eight acquisition
deadlines, 84 roles are feasible. The number where adaptive capture
saves at least one worst-case attempt decreases from 36 at zero delay
to 34 above 15,356 cycles, five above 40,000, one above 140,000 and
zero above 340,356. These counts apply over the complete modeled range
of fixed, known latency, with a policy optimized for each arrival
pattern. They preserve the strict joint ordered growth threshold
above 10 mm² per 100,000 loading cycles.

The independent audit rebuilt both specimens' rate thresholds,
verified 16,128 attempt-budget roles and replayed all 864
calendar/loss worlds of the saved policy tables. It also checked that
histories with the same observations prescribe the same action.
A read-only export retained the AE-07 and AE-05 files under their
original owners and reproduced the capture byte for byte.
[Verification](gfrp-feedback-latency-verification.json)

The arrival model uses one fixed delay for both kinds of return flag.
Variable delivery times, feedback reliability, certification by a
specified loading cycle and transfer to new specimens remain open.

## Reproduce the verification

```sh
python3.12 -B tools/check_feedback_latency_export.py \
  --freeze-sha256 49c2c4462dccdf60fb4110be12da1130a04c0ea90280ab3ab6945f41d609e853 \
  --study-sha256 52e948c9f74804e23ecb899c2c20bed903d720d606d8f1c21c7e2f6f606fe937 \
  --replay-python python3.11 --audit-python python3.12
```
