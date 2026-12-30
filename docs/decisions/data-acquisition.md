# AE-07 platform and data acquisition

Last updated: 2026-11-05

Decision recorded before classifier selection and the main study. The selected
platform is a civilian electric UAS; the sole taxonomy is **visible linear
surface indication on a motor-cover surrogate**. This is not a claim of a crack,
hidden delamination, structural severity or real inspection applicability.
The baseline is an authored, rights-controlled synthetic grayscale/telemetry
benchmark. Ground truth is the generator's geometry with zero arithmetic size
uncertainty, not a qualified physical assessment. An image-plane size estimate
requires an explicit scale and calibration reference. Occluded regions remain
unknown. Synthetic thermal/vibration correlation is an assumption, not an
established causal symptom of motor-cover damage.

Candidate audit (publisher metadata inspected 2026-11-05; no data downloaded):

| Source | Rights and evidence | Decision |
|---|---|---|
| [MVTec AD](https://www.mvtec.com/company/research/datasets/mvtec-ad) | Publisher states CC BY-NC-SA 4.0; industrial objects/textures, pixel annotations | Not selected: no demonstrated aircraft component/service identities, physical size/scale or qualified aircraft ground truth; commercial reuse restricted |
| [VisA](https://github.com/amazon-science/spot-diff) | Publisher states CC BY 4.0; object/PCB visual anomalies and segmentation masks | Not selected: no demonstrated aircraft component identities, calibrated defect sizes or corresponding aircraft telemetry |
| [NASA NDE POD guide](https://ntrs.nasa.gov/citations/20220013822) | Public-use methodology; NASA fracture-control scope | Method context only; no aircraft observations or transferable acceptance rule |

This is an applicability audit of documented metadata, not a claim to have
examined those images or exhausted all public datasets. No external data rights
are inferred. No public dataset is used to tune or validate the detector.
Authored fixtures may be used for private research and reproduction; broader
redistribution requires owner review. No people or real asset identifiers occur.

A future specimen campaign must supply serial/campaign identities, representative
cameras/lighting, calibrated scale/coverage, qualified assessor roles and NDE
where warranted, size/uncertainty/disagreement records, repeat inspections and
augmentation lineage. A reviewer study additionally needs permissions, rubric,
counterbalanced assignment, disjoint exposures, burden and actual measured time.
Neither physical POD nor a90/95 is identifiable from the present fixtures.
