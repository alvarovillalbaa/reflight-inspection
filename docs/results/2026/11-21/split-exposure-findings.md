# Fixed exposure can recover ideal count information

Last updated: 2026-11-21

The new [split-exposure successor](../../../../successors/split-exposure-v1/README.md)
proves that, at any fixed reference exposure, sufficiently fine independent
threshold-one gating approaches the optimal raw-Poisson testing risk. It gives
finite sufficient gate bounds for all **836** previously certified raw-count
pair/exposure/target roles. These are conditional mathematical certificates;
the gate counts have no established sensor or timing feasibility.

## What is proved

For two known intensity vectors a,b and N uniform gates, a count coupling gives

```
0 <= R_binary(E,N) - R_raw(E)
  <= E^2 * sum_i(a_i^2+b_i^2) / (4*N).
```

The [derivation](../../../../successors/split-exposure-v1/reference.md) shows
why count totals preserve the full count experiment, why binary saturation loses
information, and how a raw-count test applied to summed bits supplies this upper
bound. Uniform splitting minimizes this collision bound among fixed scalar
schedules. This does not establish the best schedule for exact binary risk.

E is the full-white expected photons per pixel across all gates. The actual
expected detected crop photons are E times the intensity sum under each
hypothesis; the [resource table](split-exposure-resources.csv) retains both.
Background contributes to the bound. No physical clock or readout overhead is
modeled. Taking exposure to infinity at a fixed finite gate count saturates all
positive pixels; taking gate count to infinity first recovers raw information.
The order of these two limits matters.

## Complete source cohort and results

All 576 source images, 589,824 pixels, 576 known pairs and 414 old deterministic
DN aliases remain. The four accepted exposures and three error targets give
6,912 threshold cards. Each card is tested at six gate counts fixed before the
first full new matrix: 1, 100, 10^6, 10^12, 10^18 and 10^24.

| Result on the frozen gate grid | Decisions |
|---|---:|
| Target impossible | 37,976 |
| Uniform-split classifier exists | 1,038 |
| Bounds leave target unresolved | 2,458 |
| Total | 41,472 |

Both exclusion reasons are retained when they apply: insufficient raw information
at this E, and insufficient gates under the parent's exposure-uniform bound.
Crossing a necessary count alone never yields an existence certificate.

| Reference exposure | Error target | Finite sufficient gate bounds |
|---|---:|---:|
| 10^6 | 1% | 56 |
| 10^6 | 5% | 66 |
| 10^6 | 10% | 80 |
| 10^8 | 1% | 208 |
| 10^8 | 5% | 208 |
| 10^8 | 10% | 218 |

At E=10^8 and a 10% error target, the sufficient counts range from
45,179,233,385,079,634,553 to 246,459,985,698,414,496,936. These large values
come from a conservative whole-crop collision union bound. They are neither
measured resource requirements nor exact minimum gate counts. The
[threshold table](split-exposure-thresholds.csv) checks each sufficient integer
and the failure of its predecessor under this bound.

The 5,914 raw-impossible and 162 raw-unresolved target roles remain as before;
the new bound supplies no finite sufficient count for them. All 836 raw-existence
roles have a strict enough accepted upper margin for a finite count. No cases
are discarded. Old raw and necessary-gate results are reused, not new evidence.

## Verification and limits

Twenty-four authored T2 controls pass in each of Python 3.11 and 3.12. Separate
integer pixel enumeration verifies the separable moment computation, every
threshold and all 41,472 decisions without importing the primary kernel or study.
Four exact study/audit replays pass across the two runtimes. The audit shares
source axes, probability theory and standard-library arithmetic; it is not a
formal proof checker or independent physical confirmation.

The whole-record validator rejects 22 scientific corruptions. Six derived FND-01
artifacts pass with 18 tamper refusals and three source-reference graph refusals.
Four CSVs retain 9,864 rows and 106,488 cells. The
[owner receipt](split-exposure-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-21/split-exposure-verification.json)
bind the exact files and preservation checks.

Native verification retains 26 unit tests per runtime, 1,280 corrected-main
packets, 325 incomplete packets, 640 out-of-domain packets, 166 Decimal size
checks and the 432-case split audit. Its strict analysis uses the accepted
Python 3.14 reference. The old Python 3.11 strict-analysis failure remains.
The earlier negative detector findings are unchanged. Archived source-copy
pilot/main replay, a fresh gitless network-denied export and fresh installation
remain unexecuted because Storage Guard fails; old export evidence is preserved.

No new empirical body, measurement, environment, publication, hardware action or
recovered-laptop merge occurred. Linear radiometry, gate independence and absence
of dark/read noise are assumptions. Unknown-parameter width inference, measured
sensor response and representative specimen validation remain open. A useful
next mathematical step is a tighter finite-budget testing bound that avoids
charging every harmless background coincidence; a physical step requires
independently supported radiometry, noise and readout characteristics.
