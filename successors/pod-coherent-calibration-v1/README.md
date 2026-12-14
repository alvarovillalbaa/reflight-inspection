# Shared inspector-channel calibration error under omissions

Use the same held-out sites, whole-specimen folds and 0.1-unit
signal grid as the [quorum margin study](../pod-quorum-margin-v1/README.md).
Keep the trained four-vote rule and the inherited five-vote rule.
Both begin with all 80 decisions guaranteed under up to two missing
readings. Neither rule is fitted again.
[NASA/TM-20220013822, Tables B.3 and B.4](https://ntrs.nasa.gov/citations/20220013822)

Choose a set of inspector channels and add the same signed
integer offset to those channels at every test site. Evaluate
every choice of one, two, three and all ten channels. A positive
offset can harm clean-site decisions and a negative offset can
harm flawed-site decisions. With both rules initially correct,
the other class remains correct in each direction. All counts
are conditional on the realized offset. The decision rule keeps
using its original thresholds, with two arbitrary omissions at
each site.

Three counts distinguish loss of a guaranteed correct decision,
a wrong definitive decision under at least one omission mask
including the empty mask, and a wrong decision under every mask.
For quorum k, maximum omissions m and v positive votes in the
complete panel, referral is possible at v >= k and guaranteed
at v >= k + m. A negative decision is possible at v < k and
guaranteed at v + m < k. Otherwise at least one mask yields
uncertainty. A flip in a perturbed channel can only move the
relevant count in the harmful direction within a sign.

Find every step in the maximum number of affected sites as the
offset magnitude grows. When evaluating the maximum, the
channels are shared across all sites. Also compute the envelope
obtained by allowing a separate set of channels at each site.
Exactly p channels suffice to compute the maxima for up to p
channels, by monotonicity in that direction. The audit enumerates
all omission masks over vote counts and reconstructs each step
from literal signal threshold comparisons.

This is a retrospective perturbation of the published simulated
panel. It leaves physical correlation, metrology, detection
probabilities and procedure qualification unresolved.
