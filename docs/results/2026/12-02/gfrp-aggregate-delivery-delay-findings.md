# Aggregate image delay and the GFRP evidence deadline

With zero camera-bow drift, two lost images and a **180,000-cycle
aggregate delivery budget**, one delayed return allows certification
by the eighth acquisition opportunity with **seven adaptive attempts**.
If two or more returns may be delayed, the earliest guaranteed deadline
is **55,000 cycles after the eighth opportunity**. A fixed plan with
all eight captures attains that bound. At the registered wait of
**110,000 cycles**, the best causal policy needs six attempts and the
best fixed plan needs seven. These guarantees hold across both archived
repeat calendars.
[Frozen schedules and policy evidence](../../../../successors/gfrp-aggregate-delivery-delay-v1/results/study.json)

| Bow and loss allowance | Positive delays allowed | Adaptive attempts at the eighth opportunity | Adaptive / fixed attempts at +110,000 cycles | Earliest possible wait with all eight attempts (cycles) |
|---|---:|---:|---:|---:|
| Zero drift, one loss | Any | 5 | 4 / 5 | 0 |
| Zero drift, two losses | One | 7 | 6 / 7 | 0 |
| Zero drift, two losses | Two or more | Infeasible | 6 / 7 | 55,000 |
| Independent bow, one loss | Any | Infeasible | Infeasible | 180,000 |

The “two or more” row holds with a cap of two and with any count.
The table gives causal minima at the two registered cutoffs.
The earliest wait column comes from the fixed all-eight plan
and is an exact lower bound on the wait of any policy.

With two losses and at least two delays, one failing configuration
on DEM_03 loses the fourth and fifth images and delays the seventh
and eighth past the cutoff. At 54,999 cycles after the eighth
opportunity, the first late receipt cycles cost 125,000 and
55,000 cycles, exactly exhausting the aggregate budget. At 55,000
cycles of wait that failure costs 180,002 cycles. The other
least-cost failure delays one earlier image after two losses and
already costs 195,357 cycles with zero wait. These two failure
lines exhaust the undominated possibilities for the all-eight
plan. With independent bow and one loss, losing the seventh
image and delaying the eighth just beyond the deadline can
defeat every policy up to the full budget.

The independent audit rebuilt the joint rate predicate from
AE-05 and AE-07 evidence. It checked 2,304 fixed-mask failure
profiles and 54 budget/deadline queries. It independently solved
30 causal queries over 35,800 clock worlds and checked 810
histories for the registered attaining policy. The read-only
Gitless replay reproduced the capture byte for byte with both
repository owners' evidence. The 29 unit tests, original and
corrected main replays, split and packet checks, and 16-envelope
FND-01 validation passed.
[Method](../../../../successors/gfrp-aggregate-delivery-delay-v1/README.md) ·
[Verification](gfrp-aggregate-delivery-delay-verification.json)

The time variable is archived loading cycles. The study treats
the sum of flag delays as a deterministic sensitivity input.
Measured delivery latency, image processing, reviewer time and
specimen transfer remain open.

## Reproduce the verification

```sh
python3.12 -B tools/check_aggregate_delivery_export.py \
  --freeze-sha256 ef51cf732548697eca1cc541870b8c8e20426a8f67e9d954f333f750cb6e475e \
  --study-sha256 5779ae36b9d6a3e2479df02c49edf465f331d2f2f2f52f3ea57d596aa96eebb9 \
  --replay-python python3.11 --audit-python python3.12
```
