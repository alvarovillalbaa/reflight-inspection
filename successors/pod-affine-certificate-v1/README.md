# Certifying a complete-panel decision from degraded signals

This successor keeps the same 80 simulated specimens, ten channels, two fitted
fold-specific thresholds and two common omissions. An observed channel is
either unchanged or has an unknown gain error within the registered halfwidth
and an unknown offset within 50 signal units. At most two or three observed
channels are affected. Calibration parameters stay fixed across a panel in the
archived stress cases. The new decision uses one site's observations and the
budget. It issues the full-panel joint decision only when every compatible full
signal vector gives the same definitive call. Any other input goes to review.
Missing signals are unrestricted. Labels enter scoring only.

A complete branch compares its vote count to the frozen quorum. A joint call
is positive if both branches are positive and negative if both are negative.
To certify positive, both minimum attainable counts must meet their quorums.
To certify negative, both maximum attainable counts must fall below their
quorums. Each condition is a universal quantifier over the same nonempty set,
so the two extrema can be computed separately even though the same readings
drive both decisions.

For each fixed known source value and each omission pair, the study also asks
whether **some** degraded observation can force certification to review. A
forward model and an alternative compatible explanation each get their own
budget. Per channel, the source forward interval must intersect the forward
image of the alternative threshold category. Below-threshold includes the
threshold, while above-threshold is open at that boundary. The exact
bound is the maximum number of existing votes that can flip under the two
budgets; an attained reversal in either branch is enough to lose certainty.
This calculation also covers an unchanged delivered reading under the same
inference budget. Summing possible reviews across sites for an omission pair
gives an upper bound on the shared-panel workload. The calibrations that
achieve each site's loss of certainty can differ. The archived full-panel
stress cases give attainable lower bounds at the same checkpoints.

The audit inverts the forward observation interval using exact rational corner
evaluations and computes reversal capacity via dynamic programming. It also
rechecks the per-site outcomes on all archived stress conditions with the
separate implementation. The study answers a robustness question on exposed
simulated inputs. Physical inspection performance, prevalence, the distribution
of calibration errors and human review time require separate evidence.

## Replay

Use `run_certificate.py replay` and `run_certificate.py audit` with `--freeze-sha256`
and `--study-sha256` from the verification receipt. Run scripts with `python3 -B`.
