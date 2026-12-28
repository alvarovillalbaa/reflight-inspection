# The number of slow image returns changes the GFRP evidence deadline

With zero camera-bow drift and two lost images, allowing at
most one slow return extends the eighth-opportunity guarantee
from **70,000 to 195,356 cycles** of slow latency. The extended
region needs seven attempts. If two returns may be slow, the
guarantee ends at **70,000 cycles** even with all eight attempts.
Both repeats retain their measured loading-cycle coordinates.
[Exact clock classes and causal policies](../../../../successors/gfrp-sparse-delivery-delay-v1/results/study.json)

The study keeps the inherited joint deterioration-rate criterion
on the archived DEM_03 and DEM_04 fatigue repeats. Each attempted
flag returns immediately or after a common slow delay. A successful
image arrives with its flag. A lost image can also have a slow
flag. The policy sees its previously returned flags and the
current ordinal. The slow and loss budgets are separate.
[Observation model and method](../../../../successors/gfrp-sparse-delivery-delay-v1/README.md) ·
[Fixed-delay predecessor](gfrp-certificate-deadline-findings.md)

## At 180,000 cycles of slow latency

| Bow and loss allowance | Slow returns admitted | Attempts for a certificate by the eighth opportunity | Minimum attempts with eventual returns | Wait after the eighth at that minimum, cycles |
|---|---|---:|---:|---:|
| Zero drift, one loss | One | 5 | 4 | 60,000 |
| Zero drift, one loss | Two | 6 | 4 | 180,000 |
| Zero drift, one loss | All | Infeasible | 4 | 180,000 |
| Zero drift, two losses | One | 7 | 6 | 110,000 |
| Zero drift, two losses | Two | Infeasible | 7 | 110,000 |
| Zero drift, two losses | All | Infeasible | 7 | 110,000 |
| Independent bow, one loss | One | Infeasible | 6 | 180,000 |
| Independent bow, one loss | Two | Infeasible | 7 | 180,000 |
| Independent bow, one loss | All | Infeasible | 7 | 180,000 |

With independent bow and one loss, even a single slow
return can force the full delay after the eighth opportunity.
The eventual adaptive budget still improves from seven to six
attempts whenever the slow latency exceeds 40,000 cycles,
including the unbounded final latency class.

The solver covers all 48 classes where a return can move
between acquisition opportunities and the exact terminal
readiness classes at the eighth opportunity. The independent
audit reconstructs the AE-05 and AE-07 certificate criterion,
checks 288 clock and budget combinations and replays 12
attaining policies across 10,120 scenarios. A read-only
Gitless stage reproduced the outcome using both repository
owners' pinned evidence.
[Verification](gfrp-sparse-delivery-delay-verification.json)

The result concerns the two archived repeats and the registered
binary return model. Analysis time, human review, live delivery
behavior and transfer to other specimens require separate evidence.

## Reproduce the verification

```sh
freeze=0c3b0eacd3045fe35fccad452138dde29be301d112748520d61f53051a034b49
study=fc4dc73a9acd604624b74394389ebb10989e9e36a0099ea85572e07f27183793
python3.12 -B tools/check_sparse_delivery_export.py --freeze-sha256 "$freeze" --study-sha256 "$study" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
