# AE-07: evidence triage for repeat-flight inspection

Last updated: 2026-11-05

## Abstract

The local workbench binds images, telemetry and causal component history to
template-only inspection packets, compares five transparent triage methods and
retains explicit missing evidence. A selected synthetic study of 256 inspections
in 32 independent acquisition campaigns produced 1,280 paired outcome slots.
The multimodal candidate failed the proposed 95% sensitivity target. It is not
promoted for detection or operational use. Grounded packet generation passed
software checks; physical inspection performance and human time savings remain
unmeasured.

## Question and evidence boundary

The question is whether multimodal, uncertainty-aware triage improves significant
indication detection under a fixed false-call burden, and whether evidence-linked
packets support review without inventing findings. The platform is a civilian
electric UAS motor-cover surrogate. The taxonomy is a visible linear surface
indication; size ≥4 mm is an authored benchmark significance rule. It is not a
structural severity criterion, a crack assessment or a hidden-defect claim.

Before selecting the detector, the [data decision](../docs/models/decisions/data-acquisition.md)
audited publisher metadata for industrial datasets and rejected transfer to this
aircraft claim. No downloaded data, real aircraft, participants or provider calls
were used. Synthetic geometry supplies labels and sizes; thermal/vibration
correlation is authored. The NASA POD reference is methodology within its stated
NASA scope, not an aviation acceptance threshold. No POD curve or a90/95 is fitted.

## Study and methods

Six pilot campaigns (48 cases; 240 outcome slots) estimated paired review-fraction
SD 0.184. A normal planning approximation required 14 campaigns for halfwidth
0.1; the predefined diversity floor selected 32, below the 64-campaign cap.
This calculation does not establish rare-defect sensitivity power. Two additional,
disjoint eight-campaign splits select ROC thresholds and calibrate probabilities.
Test campaigns have four specimens and two visits each. Sixteen complete test
campaigns use held-out camera/lighting, eight also a changed material. Every arm
sees the same observations and cutoff; no test label enters inference.

Comparators are fixed checklist rules, connected-region visual anomaly score,
telemetry excess score, score fusion and fusion with uncertainty/domain referrals.
See [method](../docs/references/method.md) for equations, tie-breaking, calibration
bin counts and budgets. The false-call cap is 10% on the threshold split; it is
tested again on holdout rather than assumed to transfer. Incomplete evidence
forces review in all arms. Referral does not imply a successful human detection.

One-to-one IoU ≥0.3 matching measures localized significant-defect sensitivity;
telemetry has no localization. Primary component sensitivity counts a significant
inspection as detected only when its comparator flags it. False-call fractions
use all non-significant inspections, including minor indications. Campaign
bootstrap keeps specimens, repeated visits and matched arms together. H1's two
planned contrasts use 97.5% intervals; other intervals are descriptive 95%.
All 1,280 scheduled slots were attempted and valid; there were zero retries,
unattempted slots, provider calls or purchased spend. Human seconds and energy
were not measured. Execution timing is retained but never controls inference.

## Results

| Comparator | Significant component sensitivity (95% interval) | Localized significant-defect sensitivity | False-call fraction | Estimated review fraction |
|---|---:|---:|---:|---:|
| Checklist | 94.53% [90.63%, 97.66%] | 46.88% | 25.00% | 100.00% |
| Visual | 50.78% [47.66%, 53.91%] | 51.88% | 11.72% | 50.78% |
| Telemetry | 7.03% [3.13%, 11.72%] | 0% | 15.63% | 33.20% |
| Multimodal | 0% [0%, 0%] | 0% | 0% | 25.39% |
| Uncertainty-aware | 0% [0%, 0%] | 0% | 0% | 70.31% |

Denominators: 128 significant inspections, 128 non-significant inspections and
160 significant indications. Each method has 256 inspections in 32 campaigns.
Localized and component sensitivity are different quantities, so their rates
need not agree. The complete [analysis](main-v2/analysis.json) includes size,
severity/visibility and domain strata, calibration, Brier scores, abstention,
packet completeness and all confidence intervals. The [figure](main-v2/sensitivity.svg)
compares sensitivity with estimated review fraction; [counterexamples](main-v2/counterexamples.json)
retain representative misses, false calls and changed domains.

The fusion score saturates on some nuisance evidence. Under the frozen 10%
false-call cap, validation therefore chooses a threshold above its attainable
score range. This comparator flags nothing on holdout. Its sensitivity is
50.78 percentage points below visual (97.5% interval [-54.69, -46.88]) and
7.03 points below telemetry ([-12.50, -2.34]). H1 fails; the single-modality
false-call cap also fails to transfer to holdout. No threshold was retuned.
Bootstrap [0,0] intervals in all-zero or deterministic cells describe this
empirical resampling distribution; they do not prove a population probability
of zero or establish reliability.

Under the changed domain, the uncertainty policy reduces unflagged/unrouted
significant cases by 62.5 percentage points relative to raw fusion (95% paired
interval [-68.75, -56.25]). It does so by referring every changed-domain case.
Detection sensitivity remains zero. This is routing behavior, not evidence of
successful human inspection. Overall estimated review fraction is 29.69 points
below checklist (paired interval [-40.63, -19.53]); **this is not a measured time
saving**, and the failed sensitivity constraint prevents calling it a useful
workload improvement.

All 1,280 corrected packets passed independent metadata/Decimal checks: 325
remained incomplete, 166 calibrated image-plane extent calculations were checked,
and 640 packets explicitly marked changed-domain applicability. Three deliberate
clearance/completeness tamper probes were rejected; size arithmetic is checked
separately. No maintenance release or whole-component clearance is emitted.
H3 supports the software grounding boundary only; documentation time is untested.

## Correction, provenance and reproducibility

Original pilot/main v1 are retained with their source archive. V1 erroneously
counted visual region proposals as localized findings even when the component
comparator did not flag the inspection, making its packet wording inconsistent.
`ae07-main-v2` corrects only that emission/matching rule, with an explicit
inference version. The exact threshold/calibration values and all source
observations are unchanged. This post-outcome correction reuses the original
test: it is a corrected replay, not independent confirmation. Source, protocol,
input and environment hashes plus full original and corrected ledgers/packets
remain available. A separate corrected exporter keeps v2 contract manifests
isolated from v1; the original manifests remain intact.

The original 240/1,280 slots reproduce from their retained source. The corrected
1,280 slots, tables, figure, cards, examples and envelopes reproduce in a gitless
temporary export with sockets denied. CPython 3.14 is the byte-exact analysis
reference. CPython 3.11 reproduced the corrected ledger exactly but failed the
strict analysis equality check due to small floating-point differences; the
failure and numerical comparison are retained, without a retroactive tolerance.
FND-01 validates 16 current envelopes and their linked bundle, with three
tamper rejections. Existing validator dependencies were reused read-only.
Storage Guard reported 17.5 GiB free versus 34 GiB required for an installation;
no environment, dependency or large build was created. This is source-export
proof, not fresh-install or hosted-CI proof.

## Applicability and next evidence

The reusable output is an offline evidence workbench and reproducible negative
benchmark. It can help an engineering team inspect provenance, missing coverage,
referrals and report grounding within its own evidence process. It cannot detect
real defects reliably, clear aircraft or replace qualified assessment. The
[integration boundary](../docs/references/integration.md) keeps those decisions
in the existing authorized maintenance workflow.

Next scientific work requires representative specimens, component/campaign and
augmentation lineage, calibrated equipment, trustworthy size-resolved ground
truth and qualified domain review. An actual reviewer study needs permissions,
blinded/counterbalanced assignment, disjoint exposures and measured human time.
Physical validation, reviewer results, fresh installation, hosted CI, commercial
demand and operational qualification remain unclaimed. No adjacent spec is added.
