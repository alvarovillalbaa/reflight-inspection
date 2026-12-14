# When delayed GFRP images can support a certificate

With zero camera-bow drift and up to two lost images, six attempts
guarantee the joint rate certificate by the eighth acquisition
opportunity when fixed delivery latency is **70,000 cycles or less**.
For longer latency the earliest evidence deadline is the eighth
opportunity plus **latency minus 70,000 cycles**. Six attempts
still suffice through 140,000 cycles of latency. Seven are required
above that threshold.
[Frozen method](../../../../successors/gfrp-certificate-deadline-v1/README.md) ·
[Earlier acquisition-only result](gfrp-feedback-latency-findings.md)

| Bow and loss allowance | Fixed latency in cycles | Minimum worst-case attempts | Minimum wait after the eighth opportunity at that budget |
| --- | ---: | ---: | --- |
| Zero drift, two losses | 0–140,000 | 6 | Positive part of latency minus 70,000 cycles |
| Zero drift, two losses | Above 140,000 | 7 | Latency minus 70,000 cycles |
| Zero drift, one loss | 0–140,000 | 4 | Positive part of latency minus 120,000 cycles |
| Zero drift, one loss | Above 140,000 through 340,356 | 4 | Full latency |
| Zero drift, one loss | Above 340,356 | 5 | Latency minus 120,000 cycles |
| Independent bow, one loss | 0–15,356 | 5 | Full latency |
| Independent bow, one loss | Above 15,356 through 40,000 | 6 | Full latency |
| Independent bow, one loss | Above 40,000 | 7 | Full latency |

With zero drift and one loss at 180,000 cycles of latency, four
attempts can certify after waiting 180,000 cycles. A fifth attempt
reduces the required wait to 60,000 cycles. Under independent bow
and one loss, even attempting all eight opportunities cannot
guarantee an earlier deadline than the eighth plus full latency.
Two losses remain infeasible once modeled bow drift reaches the
inherited threshold of about 0.186144943 equivalent mm per
100,000 loading cycles.
[Exact attempt and waiting frontiers](../../../../successors/gfrp-certificate-deadline-v1/results/study.json)

The certificate uses only usable images delivered by the deadline.
Success and loss flags arrive at the same fixed delay, and successful
images arrive with their flags. The two calendars keep their measured
cycle coordinates. The policy sees the ordinal and returned flags.
Arrivals exactly at the decision or evidence deadline count.

The independently reconstructed rate thresholds and Boolean
policy audit checked 26,208 combinations of clock classes,
drift regimes and loss budgets, plus 546 fixed-schedule comparisons.
The 144 saved policies were replayed across 5,280 calendar and loss
scenarios. The read-only Gitless tree retained both repository owners
and reproduced the capture byte for byte. The 26 native tests,
split and packet checks, 16 FND-01 envelopes and native isolated
replay also passed.
[Verification](gfrp-certificate-deadline-verification.json)

The timing model ends at the receipt of usable images. Analysis and
review duration, variable delivery delays and transfer to other
specimens remain open.

## Reproduce the verification

```sh
python3.12 -B tools/check_certificate_deadline_export.py \
  --freeze-sha256 408c2d0f1d10ac79bddd5df2ccb7fd8872f917a2807ed0a3cac33d132dba0ff2 \
  --study-sha256 37076bb8f63e69dae7f6e6ac7ab6b708ef56027dded1effaeb5994ef393efed5 \
  --replay-python python3.11 --audit-python python3.12
```
