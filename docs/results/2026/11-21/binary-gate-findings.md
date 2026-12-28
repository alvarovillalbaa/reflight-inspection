# Exposure-uniform limits of saturated binary image gates

Last updated: 2026-11-21

All576known Gaussian pairs are unable to attain10%equal-prior binary error
with100independent threshold-one binary gates,for every fixed exposure
schedule covered by the model. Increasing photons within those gates cannot
remove this lower bound. This is an authored channel result,not a measured
camera limit. Read the [successor](../../../../successors/binary-gate-v1/README.md),
[protocol](../../../../successors/binary-gate-v1/protocol.json),
[derivation](../../../../successors/binary-gate-v1/reference.md),
[source review](../../../../successors/binary-gate-v1/source-review.json) and
[workspace verification](../../../../../docs/results/2026/11-21/binary-gate-verification.json).

The channel records only whether at least one photon arrives in each of1024
pixels per gate. It reuses every frozen ideal Gaussian intensity interval,
background,crop,pair and old DN-equality diagnostic. Pixel/gate counts are
independent. Exposures may vary by pixel/gate but are fixed in advance and
common to the two known hypotheses. No total photon budget,time,read noise,
afterpulsing,dead time or adaptive schedule is modeled. This is distinct from
both raw count observation and the old deterministic DN rounding.

The sharp scalar speed constant is enclosed in[0.64761023,0.64761024].
A square-root probability chord bound and finite product inequality give
a conservative per-image affinity lower bound b valid at every exposure.
The K-gate lower error bound is(1-sqrt(1-b^(2K)))/2. It excludes a target
alpha whenever b^(2K)>4alpha(1-alpha). No estimator-unbiasedness or
Cramer–Rao argument is required. Every source lower intensity is positive,
so all576pairs support the theorem;none is dropped.

Counts below are excluded / not excluded by this bound. The second count
supplies no existence or sufficient-performance claim.

| Independent binary gates | Error1% | Error5% | Error10% |
| --- | --- | --- | --- |
| 1 | 576 / 0 | 576 / 0 | 576 / 0 |
| 100 | 576 / 0 | 576 / 0 | 576 / 0 |
| 10,000 | 576 / 0 | 576 / 0 | 572 / 4 |
| 1,000,000 | 508 / 68 | 490 / 86 | 482 / 94 |
| 100,000,000 | 368 / 208 | 350 / 226 | 334 / 242 |

All8640target roles resolve arithmetically:7712exclusions and928instances
where the bound no longer excludes. At100million gates,252of288
transverse-variance-matched pairs still cannot reach10%error. All414old
equal-DN pairs remain in the cohort;their deterministic equality is neither
transferred to the new probability laws nor removed from the parent study.

All1728necessary-gate cards have adjacent integer boundaries. Their
first-not-excluded integer describes this conservative certificate alone.
The median columns bracket the middle two order statistics across576pairs.

| Target error | Smallest necessary gates | Middle-pair bracket | Largest necessary gates |
| --- | --- | --- | --- |
| 1% | 28,020 | [1,087,490,957,1,087,491,070] | 121,623,419,975,247,944 |
| 5% | 14,412 | [559,328,421,559,328,479] | 62,554,483,744,566,117 |
| 10% | 8,866 | [344,088,542,344,088,578] | 38,482,366,137,182,077 |

These are necessary gate counts. They do not establish the exact optimal
threshold,an achievable classifier,physical time or a feasible photon budget.
The pairs remain simple known hypotheses;unknown blur/phase/contrast/width
inference and native detector performance remain open.

The [study](../../../../successors/binary-gate-v1/results/study.json) and
[audit](../../../../successors/binary-gate-v1/results/audit.json) bind all roles.
Separate arithmetic validates the constant root signs,reconstructs589824
pixel endpoint pairs,recomputes all contribution ceilings,and checks every
power enclosure,target and both sides of each threshold. It shares theory
and frozen Gaussian axes;it does not recompute the older Gaussian integrals,
constitute a formal proof checker or supply independent physical observations.
No precision,cohort or threshold was tuned after complete outcomes.

The [analysis](binary-gate-analysis.json) binds lossless tables of
[576pairs](binary-gate-pairs.csv),[1728thresholds](binary-gate-thresholds.csv),
[8640queries](binary-gate-queries.csv) and[120strata](binary-gate-strata.csv).
All84,600table cells are checked by complete byte reproduction;the exact count
is recorded in the analysis and closing receipt. Twenty-two small controls
per runtime,four exact study/audit replays,17complete-report corruption
refusals and five derived FND01 artifacts with15tamper refusals pass.

Native26unit tests/runtime,the1280slot main replay/analysis,432case split
audit,1280packet grounding checks,166Decimal size checks and16existing
FND01envelopes remain valid. The325incomplete/640OOD packets and original
failed sensitivity remain. The photon parent's24controls/runtime also pass.
Frozen protocols,source images,labels,thresholds,packets and earlier outcomes
are unchanged. No package install,hardware,provider,publication,branch,
commit,PR or recovered-laptop merge occurred. Storage Guard reports9.4GiB
free against34required;fresh gitless export and archived source-copy
pilot/main replay were not rerun. Existing evidence is preserved separately.

Next scientific work should characterize real radiometry and binary readout,
then add supported dark/read effects and representative specimens before
physical claims. Mathematically,the optimal exposure/gate tradeoff under a
fixed photon resource and composite unknown-parameter inference stay open.
The portfolio objective remains active and operating authority is none.
