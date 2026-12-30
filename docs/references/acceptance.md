# AE-07 acceptance map

Last updated: 2026-11-05

The owning specification is preserved byte-for-byte in
`docs/provenance/AE-07-reflight-inspection.md`. Delivery concerns the local software
and bounded synthetic research it permits. Physical validation, qualified human
research review and time-saving experiments remain separate and unclaimed.

| Requirement | Authoritative implementation and evidence |
|---|---|
| R1 identity, provenance, missing evidence | `evidence.load_case`, case manifests, full packets, `scripts/verify.py`, T2 identity/units/hash/causality fixtures |
| R2 group/campaign/duplicate splits; frozen calibration | `scripts/splits.py`, disjoint threshold/calibration/test manifests, original `main-freeze.json`/`frozen-model.json`; corrected `main-v2-freeze.json`/`frozen-model-v2.json` preserves every numerical threshold |
| R3 matched comparators, strata and uncertainty | five-arm complete ledger; `scripts/analyze.py`, `reports/main-v2/analysis.json` includes component/defect sensitivity, false calls, abstention, calibration and estimated workload |
| R4 no invented size, completeness or release | template-only packets; independent Decimal/metadata verification of every packet; incomplete example plus deliberate claim and hash tamper rejections |
| R5 proposed 95% sensitivity target | `target_95_percent` contains interval and paired estimated review fraction. Failure is retained; no target success claimed without lower bound ≥0.95 |
| R6 time claims bounded; negative results | resources and analysis explicitly mark human time unmeasured; fractions/field counts are estimates; thesis retains null/negative results |
| T1 scope/taxonomy/modalities/ground truth | pre-model data acquisition decision; authored visible linear indications, generator labels, no qualified physical ground truth |
| T2 evidence ledger/template packet | ingestion, packet API/CLI, service/replacement scope and causal cutoff, hash-linked immutable event history |
| T3 checklist/visual/telemetry/multimodal | transparent scores, validation ROC selection, held-out synthetic calibration with bin counts, fifth uncertainty comparator |
| T4 held-out/domain/abstention/grounding | nominal vs new camera/lighting/material; occlusion/dirt/false telemetry/missing scale/configuration; label-separated inference. Human study not executed; its prerequisites remain documented |
| T5 thesis/cards/errors/integration | `reports/thesis.md`, detector/evidence cards, counterexamples, file-based maintenance workflow boundary |
| Common protocol, pilot, sample size, failures, provenance | immutable pilot/main protocol/freeze, pilot-based planning record, full ledger/resource accounting and source-register hashes |
| Reproduction and interchange | original pilot/main source-snapshot recomputation, corrected v2 replay, JSON/SVG reproduction, FND-01 linked-bundle/tamper checks, gitless network-denied export, guarded private publication receipts |

Synthetic size strata and statistical intervals are benchmark diagnostics, not
physical probability of detection. Report generation is evaluated separately
from detector sensitivity. No reviewer outcome is imputed from a referral.
