# GFRP inspection cadence during camera outages

How many elapsed loading cycles can a camera blackout cover before
the archived images lose their certificate of ordered growth contrast
above 10 mm² per 100,000 cycles? Keep the prior ±4 mm absolute bow
cap, ±5 mm independent transverse shifts and full nonnegative bow-drift
domain. Use the same schedule of archived ordinals in both 40 N·m
repeats. Each repeat retains its own measured image cycle coordinates.
[Parent rate curves](../../docs/results/2026/11-27/gfrp-continuous-cadence-findings.md) ·
[Published benchmark data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

A closed blackout misses all scheduled frames it covers. For a proposed
lost subset, an observed frame between two lost frames forces a
separation between the blackout intervals. The shortest construction
starts with one interval per consecutive run of lost scheduled frames.
If the outage count allows another split, place it across the largest
remaining gap within any run. The saved cycle length is exactly that
gap. A single lost frame has zero minimum duration in this model.
The two-outage limit applies to the **sum** of interval lengths.

Every retained mask has an audited first bow drift at which its
rate certificate is at most the target. Each failing retained
mask therefore contributes one exact drift onset and one exact
minimum blackout duration. At any drift, minimize over active
failures in both repeats. Maximize that first failing duration
over the scheduled masks of the chosen size and issue. The result
is a right-continuous step function in drift with a constant tail.
If the first failing duration is `W`, the guarantee holds for
total duration less than `W` and a concrete loss pattern reaches
failure at `W`. A zero `W` excludes even a zero-duration guarantee.

The audit enumerates all unions of up to two closed intervals with
scheduled-frame endpoints. It checks the saved shortest witnesses
and each maximizing schedule at every inherited drift onset. The
zero-duration skyline must agree with the previous arbitrary one-
or two-frame omission result.

```sh
python3.12 -B run_outages.py seal
python3.12 -B run_outages.py capture --freeze-sha256 FREEZE
python3.11 -B run_outages.py replay --freeze-sha256 FREEZE --study-sha256 CAPTURE
python3.12 -B audit_outages.py --freeze-sha256 FREEZE --study-sha256 CAPTURE
```
