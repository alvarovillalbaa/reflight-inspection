# Causal acquisition under isolated camera losses

The [blackout study](../gfrp-camera-outage-v1/README.md) fixes all
capture ordinals before the first image. This successor allows each
decision to depend on which earlier attempts returned an image.
Only the eight archive ordinals are available. Both published
40 N·m specimens follow the same policy with their own measured
loading-cycle coordinates. Damage values and specimen labels do not
enter the branching rule.

At a fixed drift limit a retained mask succeeds if its inherited
rate lower bound is strictly above 10 mm² per 100,000 loading
cycles in both repeats. The joint predicate changes at the earlier
of each mask's two exact failure onsets. At an onset the mask is
already ineligible. A mask that certifies with fewer images can
still be used when more images are present, since the certificate
maximizes over ordered pairs within the retained mask.

A state records the next available ordinal, the received mask and
the losses still permitted. A successful state may stop at no
additional cost. Otherwise one may skip the next ordinal or
attempt it. An attempt costs one and requires both the returned
and missing branches to win whenever a loss remains. Backward
induction gives the minimum worst-case number of attempts. With
that budget fixed, run a second optimization for the shortest
no-loss branch, preferring earlier decisive ordinals. The fixed
comparator may also stop early on its predetermined mask.

The audit checks complete drift coverage using the independently
recomputed onsets from the continuous curves. It rebuilds
feasibility under integer attempt budgets, checks the no-loss
tie value and executes every branch of the captured policies.
The benchmark supplies measured image times and front profiles.
Loss patterns and registration allowances are modeled.
[Published GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
