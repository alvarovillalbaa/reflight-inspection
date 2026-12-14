# Shared channel omissions and calibration shifts

The [parent study](../pod-coherent-calibration-v1/README.md) shifts the
same channels at all sites and lets omissions vary by site. Here a
single omission mask also applies to the entire panel. The shift can
affect an omitted channel, which then contributes no observed vote.
Use the same fixed held-out thresholds, quorum and maximum of two
missing channels, and the simulated 40 clean and 40 flawed sites.
[NASA/TM-20220013822](https://ntrs.nasa.gov/citations/20220013822)

With `v` observed positive votes and `m` omissions, a panel certainly
refers at `v >= q` and gives a definite negative at `v+m < q`. The
remaining cases are unresolved. Correct-decision loss counts both
wrong and unresolved sites. A positive offset can cause loss on a
clean site, and a negative offset can cause loss on a flawed site.
Each sign uses its own 40-site maximum. The unchanged nominal panel
has no loss under the registered omissions.

For each common pair of masks, extract the first offset where a site
loses its correct decision and the first offset where it gives a wrong
definitive decision. An unresolved interval lies between these two.
Sweep the event counts, take each metric's maximum over the common
masks, and retain an attaining mask at each registered magnitude.
Maxima for different metrics can use different masks.

The audit independently translates literal signals at every crossing
and adjacent tick. It encodes each site's observed vote count in a
separate padded integer field and computes the decision masks for
every channel assignment. Wrong definitive decisions have the same
worst-case counts as before because observing all channels is allowed.
Missing channels widen uncertainty without creating a new definitive
wrong decision for a fixed set of complete votes.

The output describes a declared dropout and calibration model on a
simulated example. Physical inspection reliability and authority to
release hardware remain outside the study.
