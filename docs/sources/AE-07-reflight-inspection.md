# AE-07 — Fast, trustworthy inspection before repeat flight

**Proposed repository:** `reflight-inspection`  
**Status:** Proposed research specification, 2026-10-28; no maintenance release authority or validated inspection procedure.  
**Intent source:** [eng-research, Aerospace table → Fast, trustworthy reflight inspection and maintenance](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae). The source does not identify aircraft class, defect type, inspection modality, or meaning of “reflight.”

## 1. Research objective and boundary

The proposed first study is repeat-flight inspection for a civilian electric uncrewed aircraft, combining visual inspection evidence, selected telemetry anomalies, and maintenance history. This keeps the work compatible with the portfolio's sensing aircraft and electric propulsion themes. A reusable-launch-vehicle interpretation is possible but remains unresolved and is not silently added to the program.

The thesis asks whether an uncertainty-aware inspection triage workflow can reduce review effort while preserving or improving defect-detection sensitivity on the same evidence. “Trustworthy” is operationalized as calibrated detection performance, traceable evidence, explicit unknowns, and appropriately routed review. Faster processing alone is insufficient. The research output recommends investigation or review; it does not certify airworthiness or automatically clear an aircraft to fly.

The independent product is a local inspection-evidence workbench: ingest images and telemetry, associate them with component identity and configuration, flag anomalies, produce an auditable inspection packet, and measure reviewer workload. It can be used by an engineering team with its own approved maintenance process. Commercial applicability remains a proposal rather than demonstrated demand.

## 2. Research questions and hypotheses

RQ1: do visual and telemetry signals provide complementary defect evidence? RQ2: can abstention improve reliability under new cameras, lighting, materials, and aircraft configurations? RQ3: does evidence-linked assistance improve human review time without increasing missed significant defects?

H1: multimodal triage improves sensitivity at a fixed false-call burden compared with either modality alone. H2: an uncertainty threshold selected on validation data improves performance on a held-out domain by routing ambiguous cases to review. H3: a constrained report generator reduces documentation time without inventing inspection findings. Negative results, including increased review burden or unsupported confidence estimates, are valid thesis findings.

Limit the first defect taxonomy to a chosen component/material class with credible labels. Surface scratches, coating changes, cracks, impact damage, loose fasteners, and internal delamination are not interchangeable classes and may require different modalities. Do not claim an RGB image detects hidden structural defects simply because it correlates with a label in one dataset.

## 3. Data, evidence, and interfaces

Create a data-acquisition decision record before model selection. Audit available public datasets for provenance, license, component identities, defect-size labels, and acquisition conditions. If they do not support the intended defect claim, narrow the research claim or specify a future specimen campaign. No ready-made aircraft defect dataset is assumed available.

For real inspection data, ground truth may require qualified assessment, nondestructive evaluation, or teardown; record the actual method and uncertainty. Synthetic defect images can stress interface behavior and augmentation, but cannot establish real probability of detection. Augmentation descendants inherit their parent's specimen split.

| Artifact | Required content |
|---|---|
| Asset/component | Stable identity, configuration/version, material, service or test history, replacement events, inspection applicability |
| Image/measurement | Original hash, camera/sensor configuration, scale or calibration, pose if known, lighting, timestamp, units, quality flags |
| Defect label | Type, location, size in m where measurable, ground-truth method, assessor identity/role reference, uncertainty, unresolved disagreements |
| Triage output | Finding/probability, confidence semantics, evidence regions, out-of-domain flags, abstain/review decision, model/version |
| Inspection packet | All observations, missing required evidence, linked procedure reference, reviewer disposition, immutable event history |

A “no anomaly found” result is distinct from “sufficient inspection evidence collected” and from “return to service approved.” Model-generated narrative must preserve those distinctions. Missing scale prevents a physical defect-size estimate; missing coverage prevents claiming the whole component was inspected.

## 4. Methods and comparators

Implement a checklist/rule baseline, a simple visual classifier or anomaly detector, a telemetry-threshold baseline, and a multimodal candidate. A report-generation component is evaluated separately from defect detection so persuasive prose cannot conceal a weak detector. Use evidence-grounded templates before adding a generative model.

If a comparative reviewer study becomes feasible, preregister blinded cases and randomize assistance order or use a counterbalanced design. Repeated exposure to the same image can create a learning effect; separate image sets or model it explicitly. Obtain the necessary participant and data permissions before the study. Until such a study is actually executed, report only algorithmic and workflow simulation results, not measured human time savings.

Split by aircraft or physical specimen and acquisition campaign. Hold out a camera/lighting domain and, where data permits, a new material or geometry. Do not let near-duplicate crops, augmented images, or repeated inspections of the same defect cross train/test boundaries. Use temporal splits for telemetry and avoid incorporating maintenance outcomes that occur after the inspection time.

Measure defect-level and component-level sensitivity, false-call rate per inspection, calibrated probability, abstention rate, reviewer workload, and end-to-end packet completeness. Report severity and defect-size strata. “Accuracy” on an imbalanced collection is not a sufficient primary metric. Define the detection match rule and how multiple predictions on one defect are counted.

## 5. Probability of detection and evidence limits

[NASA's NDE probability-of-detection guidebook](https://ntrs.nasa.gov/citations/20220013822) is a primary methodological reference for designing detection studies [AER-S12]. Its NASA fracture-control scope must not be presented as a universal civil-aircraft acceptance rule. Use its study-design perspective to distinguish a labeled-image score from evidence about a physical inspection method.

If size-resolved ground truth and study coverage support a fitted probability-of-detection curve, report the model form, confidence interval, and applicability. An `a90/95`-style quantity describes the defect size associated with a specified detection probability and confidence bound; do not calculate or advertise it from inadequate data or an unjustified fit. If the data cannot identify the curve, report that limitation rather than extrapolating a reassuring number.

Preregister meaningful missed-defect and workload differences, with sample size based on the intended confidence bound and clustering by specimen. Analyze defect detection and reviewer decisions separately. Zero missed defects in a small selected sample is not evidence of universal detection. Include difficult negatives, dirt/lighting artifacts, occlusion, damaged sensors, incomplete views, and configuration mismatch.

## 6. Acceptance gates

- **AE-07-R1:** Every case resolves to an asset/component identity and evidence provenance. The software flags missing coverage, calibration, configuration, and ground-truth uncertainty.
- **AE-07-R2:** Specimen/campaign split audits show no near-duplicate or augmentation leakage. Thresholds and calibration are frozen before final testing.
- **AE-07-R3:** All comparators receive the same cases. Report sensitivity, false-call burden, abstention, uncertainty, and workload by defined defect strata.
- **AE-07-R4:** Generated packets contain no unsupported defect-size, whole-component clearance, or maintenance-release claim. A deliberately incomplete evidence fixture must remain incomplete after summarization.
- **AE-07-R5:** A proposed triage target is at least 95% sensitivity on a declared significant-defect subset, assessed with a confidence interval and paired workload analysis. This is an experimental target, not a demonstrated value or aviation approval criterion; failure is a valid research outcome and prevents describing the detector as meeting that target.
- **AE-07-R6:** Every claimed time saving is supported by an actual executed study with stated denominator and uncertainty, or explicitly labeled an estimate. The final package supports null or negative conclusions.

## 7. Reuse and delivery sequence

Require FND-01 `research-contracts`. Consume optional AE-01/AE-02 component configuration cards, AE-05 `propulsion-durability` health alerts, and AE-06 `coupled-flight-validation` evidence about telemetry models. Publish deidentified, rights-cleared error cases to AI-03 `data-feedback`; publish inspection/report evaluation cases to AI-01 `evaluation-lab` and evidence-grounding checks to AI-02 `factuality-uncertainty`. AI-05 `context-memory` may index versioned service history with strict asset separation. AI-04 `objectives-oversight` may evaluate escalation quality. Every connection is optional artifact exchange beyond the shared contract.

Proposed structure: `asset_cards/`, `src/ingestion/`, `src/vision/`, `src/telemetry/`, `src/triage/`, `src/reports/`, `data_cards/`, `splits/`, `evaluation/`, and `thesis/`.

1. **AE-07-T1:** Resolve platform, defect taxonomy, inspection modality, and credible ground truth.
2. **AE-07-T2:** Build the evidence ledger and a template-only inspection packet with completeness checks.
3. **AE-07-T3:** Reproduce single-modality baselines and implement the multimodal candidate.
4. **AE-07-T4:** Run blinded held-out evaluation, domain shift, abstention, and narrative-grounding tests; execute a reviewer study only when its prerequisites are met.
5. **AE-07-T5:** Publish the thesis, detector/evidence cards, counterexamples, and a clearly bounded integration specification for an existing maintenance workflow.

Progress to physical inspection validation requires representative specimens, trustworthy ground truth, calibrated inspection equipment, and qualified domain review. A software benchmark cannot substitute for those missing elements.
