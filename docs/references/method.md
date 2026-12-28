# Model and measurement contract

Last updated: 2026-11-05

The P2 PGM reader supports 8–256 pixels per axis, 8-bit intensities, comments and
a 2 MB input ceiling. It verifies original byte hashes and confined paths. The
visual comparator subtracts the median background, connects pixels at least
24 DN darker, and scores each region by maximum bounding extent / 18 pixels ×
mean contrast / 80 DN, capped at one. This is a simple anomaly detector, chosen
after the data decision. It is not a trained aircraft classifier. Telemetry uses
the latest sample available at inspection time, taking the maximum of normalized
temperature and vibration excess. Temperatures are K and acceleration is m/s².
Multimodal score is `1-(1-visual)*(1-telemetry)`; this algebra is a score and does
not assert statistical independence. A separate five-bin calibration provides
Laplace-smoothed synthetic frequencies, with bin counts retained. Unknown camera,
lighting or material invalidates calibration applicability and forces the
uncertainty arm to review. Every arm routes incomplete evidence to review.

Checklist: fixed visual 0.35 / telemetry 0.5 thresholds plus available history,
and every case receives review. Visual, telemetry and multimodal thresholds
maximize significant-component sensitivity under validation false-call fraction
≤0.1; ties minimize false calls then use the higher threshold. The uncertainty
arm uses multimodal detection and a validation-selected probability interval,
subject to ≤50% algorithmic ambiguity referrals before mandatory missing/OOD
referrals. No review is treated as a successful human defect detection.

Main threshold selection and probability calibration use separate campaigns;
neither uses test labels. Repeated visits and augmentation descendants remain
within specimen and campaign. Raw hash and brightness-invariant pixel MAE audits
reject cross-split near duplicates under a declared rule. This rule does not
prove arbitrary crop/rotation detection; unregistered transforms are forbidden.

Significant synthetic indications have declared length ≥0.004 m. Component
sensitivity is flagged inspections / inspections with a significant indication.
Defect sensitivity uses one-to-one greedy matching by descending IoU ≥0.3,
restricted to significant labels; each prediction/defect matches once. Telemetry
has no localized predictions and thus zero defect-localization sensitivity,
while its component sensitivity remains meaningful in the synthetic model.
False-call fraction is flagged non-significant inspections / all non-significant
inspections, including minor indications under the primary significant-only task;
false localized calls are unmatched regions / all inspections. Separate strata
show minor, visible, faint, occluded, negative, size and acquisition domain.

Workload is the fraction routed to review plus a descriptive count of fields and
regions in packets. These are estimates/proxies, never human seconds or savings.
Abstention, mandatory review, invalid rows and unattempted rows have distinct
counts. All scheduled cases remain in the ledger. A failed detection row is
counted as a miss for primary component/defect sensitivity. Report Brier score,
five-bin calibration and packet completeness separately from detection.

Paired bootstrap resamples complete acquisition campaigns, keeping repeated
specimens/cases and matched arms together. Main H1 contrasts use 97.5% intervals
for two planned single-modality comparisons; descriptive metrics use 95%.
Intervals describe this selected synthetic mixture, not physical POD. The 95%
sensitivity target is assessed with an interval and paired workload analysis;
it may fail. H2 reports unflagged significant referrals and unresolved significant
cases, without assuming reviewers find defects. H3 checks packet grounding;
actual documentation time remains unmeasured. No a90/95 fit is attempted.

V2 correction: localization and packet findings are emitted only for flagged
inspections; raw image region proposals remain diagnostic features. Main-v1
mistakenly counted those proposals independently of the component decision.
V2 retains the same evidence and threshold/calibration values; it is a corrected
replay with a declared post-outcome deviation. The source snapshot and original
results remain available. No conclusion is upgraded into independent evidence.

## Successor telemetry identity admission

The [identity-bound successor](../../successors/identity-bound-v1/README.md)
refuses unknown/foreign telemetry component or configuration before feature
extraction. V2 only marked a mismatch as missing while still using those samples
in the target's score and calibrated-bin lookup. The successor changes admission,
not thresholds, calibration or fusion. Matched/missing evidence behavior and
the first synthetic outcomes remain unchanged. This consistency check does not
establish physical identity, real defect detection or maintenance authority.
