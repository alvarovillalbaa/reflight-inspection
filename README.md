# Reflight inspection evidence workbench

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

Last updated: 2026-12-04

AE-07 is an offline Python workbench for component-bound image/telemetry ingestion,
transparent anomaly triage, uncertainty referrals and immutable inspection
packets. Its included research uses authored motor-cover surrogate images and
telemetry, with five matched comparators. It recommends investigation or review;
it cannot authorize maintenance release or flight.

With ±15% initial gain and ±3 signal units of reference noise,
a reference near 204.58895 units tolerates 0.258388 percentage
points of gain drift before the first possible referral.
[Findings](docs/results/2026/12-04/pod-affine-reference-drift-findings.md) ·
[Verification](docs/results/2026/12-04/pod-affine-reference-drift-verification.json)

With reference readout error, the first possible referral occurs at 3.9425
signal units for a 200-unit reference and ±5% gain. At ±15% gain a reference
of 203.8 maximizes this threshold over 200–240 units and reaches 3.5275.
The model holds calibration fixed between the reference and the panel.
[Findings](docs/results/2026/12-03/pod-affine-reference-noise-findings.md) ·
[Verification](docs/results/2026/12-03/pod-affine-reference-noise-verification.json)

One exact 200- or 220-unit reference per available channel reduces the
worst simulated certification workload to zero in all eight gain and
affected-channel cases. This includes the case with 41 reviews before
reference measurement and the 15% gain case with 43. The model requires
the reference and specimen observations to share the same calibration.
[Findings](docs/results/2026/12-03/pod-affine-reference-findings.md) ·
[Verification](docs/results/2026/12-03/pod-affine-reference-verification.json)

The exact worst-case certification workload is 41 reviews out of 80 at
±5% gain and ±50 signal units of offset, with two shared omissions and up
to three affected channels. At ±15% gain it rises to 43. The same frozen
simulated panel supplies a calibration that attains each maximum.
[Findings](docs/results/2026/12-03/pod-affine-shared-certificate-findings.md) ·
[Verification](docs/results/2026/12-03/pod-affine-shared-certificate-verification.json)

At ±5% gain and ±50 signal units of offset with two shared omissions and
up to three affected channels, a certification rule refers the earlier
missed defect for review. Every definitive call agrees with the frozen
complete-panel rule. An archived calibration produces 31 reviews of 80,
and the proven upper bound across shared calibrations is 43.
[Findings](docs/results/2026/12-03/pod-affine-certificate-findings.md) ·
[Verification](docs/results/2026/12-03/pod-affine-certificate-verification.json)

With two shared omissions, up to three affected channels, ±5% gain
and ±50 signal units of offset, the joint rule can miss a flaw while
referring zero sites. Agreement avoids definitive errors at that bound
with up to six referrals across the 80 simulated sites. At ±15%,
both rules can miss a flaw with zero referrals.
[Findings](docs/results/2026/12-03/pod-affine-workload-findings.md) ·
[Verification](docs/results/2026/12-03/pod-affine-workload-verification.json)

With three affected channels, two missing readings and an
additive allowance of ±50 signal units, the first simulated
definitive miss needs a 3.99% gain error under the joint rule.
Requiring agreement raises the first missed-flaw threshold
to 14.73%.
[Findings](docs/results/2026/12-03/pod-affine-calibration-findings.md) ·
[Verification](docs/results/2026/12-03/pod-affine-calibration-verification.json)

With up to two shifted channels, none of the panel rules
can issue a wrong definitive call for zero through four
missing readings. With three shifted and two missing channels,
agreement raises the first false-negative radius from 60.4
to 93.2 signal units. At zero bias and three missing readings,
agreement raises worst-case review from two to seven specimens.
[Findings](docs/results/2026/12-03/pod-first-definitive-error-findings.md) ·
[Verification](docs/results/2026/12-03/pod-first-definitive-error-verification.json)

When each simulated specimen can lose a different pair of
readings, the combined rule still refers at most four of 80
sites at ±100 signal units. At ±200, two distinct outage pairs
raise the joint maximum from 13 to 15 and the flawed-site maximum
remains two.
[Study](successors/pod-outage-diversity-v1/README.md) ·
[Findings](docs/results/2026/12-03/pod-outage-diversity-findings.md) ·
[Verification](docs/results/2026/12-03/pod-outage-diversity-verification.json)

At ±100 signal units and two shared missing channels, using
both frozen vote rules reduces worst-case review from six
to four sites. The worst flawed-site count stays at two.
[Study](successors/pod-joint-quorum-v1/README.md) ·
[Findings](docs/results/2026/12-03/pod-joint-quorum-findings.md) ·
[Verification](docs/results/2026/12-03/pod-joint-quorum-verification.json)

With ±200 units of modeled calibration error, the five-vote
rule has at most 13 unresolved sites when two channels are
missing across the simulated NASA panel. With site-specific
omissions it reaches 15 with 29 missing readings and the same
two-reading per-site limit.
[Study](successors/pod-mixed-omissions-v1/README.md) ·
[Findings](docs/results/2026/12-02/pod-mixed-omissions-findings.md) ·
[Verification](docs/results/2026/12-02/pod-mixed-omissions-verification.json)

With two losses, zero bow drift and a 180,000-cycle aggregate
delivery budget, two delayed returns force at least 55,000
cycles of wait after the eighth opportunity. Eight fixed attempts
attain that deadline. At a 110,000-cycle wait, six adaptive
attempts suffice compared with seven fixed attempts.
[Study](successors/gfrp-aggregate-delivery-delay-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-aggregate-delivery-delay-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-aggregate-delivery-delay-verification.json)

With zero bow drift and two lost GFRP images, one possible
slow return permits certification by the eighth opportunity
through 195,356 cycles of slow latency. Two possible slow
returns limit that guarantee to 70,000 cycles.
[Study](successors/gfrp-sparse-delivery-delay-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-sparse-delivery-delay-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-sparse-delivery-delay-verification.json)

With zero camera-bow drift and two lost GFRP images, six
attempts certify by the eighth opportunity through 70,000 cycles
of fixed delivery latency. A longer delay requires a wait of
latency minus 70,000 cycles. Independent bow with one loss
requires the full delivery wait after the eighth opportunity.
[Study](successors/gfrp-certificate-deadline-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-certificate-deadline-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-certificate-deadline-verification.json)

For one missing image and independent bow on the archived
GFRP repeats, the exact worst-case adaptive count stays at five
with fixed return latency through 15,356 cycles. It rises to
six through 40,000 cycles and to the fixed plan's seven above
that boundary.
[Study](successors/gfrp-feedback-latency-v1/README.md) ·
[Findings](docs/results/2026/12-02/gfrp-feedback-latency-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-feedback-latency-verification.json)

With one potentially missing image and independent modeled bow,
an adaptive rule needs at most five attempts on both archived
40 N·m GFRP repeats. The best fixed schedule needs seven.
The same archive deadline applies to both. The two-loss
guarantee fails at the same drift threshold for both rules.
[Findings](docs/results/2026/12-02/gfrp-adaptive-cadence-findings.md) ·
[Verification](docs/results/2026/12-02/gfrp-adaptive-cadence-verification.json)

The seven-image plan using ordinals 1–5, 7 and 8 matches all
eight across the full modeled drift range with one or two GFRP
camera blackouts. Under independent bow the first failing single
blackout spans 15,573 loading cycles. Two isolated missing images
can already break the certificate.
[Study](successors/gfrp-camera-outage-v1/README.md) ·
[Findings](docs/results/2026/11-28/gfrp-camera-outage-findings.md) ·
[Verification](docs/results/2026/11-28/gfrp-camera-outage-verification.json)

With ±100 signal units of independent calibration error on two
channels, four votes can leave two clean and two flawed sites
unresolved simultaneously in the simulated NASA panel. The
maximum total is seven under either offset model.
[Study](successors/pod-differential-bias-v1/README.md) ·
[Findings](docs/results/2026/11-28/pod-differential-bias-findings.md) ·
[Verification](docs/results/2026/11-28/pod-differential-bias-verification.json)

Sharing the missing channels across the simulated NASA panel
keeps the +100 two-channel maxima at seven and six unresolved
sites for the four- and five-vote rules. The largest difference
from site-varying omissions is two sites across the full grid.
[Study](successors/pod-shared-omissions-v1/README.md) ·
[Findings](docs/results/2026/11-28/pod-shared-omissions-findings.md) ·
[Verification](docs/results/2026/11-28/pod-shared-omissions-verification.json)

With up to two coherently biased inspector channels and two
missing readings, neither frozen quorum gives a definitive
wrong decision on the simulated NASA panel. At +100 signal
units the shared two-channel model makes at most seven clean
sites unresolved with four votes. The site-by-site envelope is 34.
[Study](successors/pod-coherent-calibration-v1/README.md) ·
[Findings](docs/results/2026/11-27/pod-coherent-calibration-findings.md) ·
[Verification](docs/results/2026/11-27/pod-coherent-calibration-verification.json)

In the simulated NASA panel, a four-vote rule fitted on training
specimens keeps all 80 held-out decisions at ±15.5 signal units
with up to two missing readings. At three missing readings,
none of the tested quorums gives a complete training fit.
[Study](successors/pod-quorum-margin-v1/README.md) ·
[Findings](docs/results/2026/11-27/pod-quorum-margin-findings.md) ·
[Verification](docs/results/2026/11-27/pod-quorum-margin-verification.json)

With one omitted GFRP image, the fixed plan using archived
positions 1–5, 7 and 8 matches all eight across the entire
modeled camera-drift range. Six also match eight through
4.137831479 equivalent mm per
100,000 cycles. Exact curves now cover all 768 retained masks.
[Study](successors/gfrp-drift-cadence-v1/continuous-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-continuous-cadence-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-continuous-cadence-verification.json)

In the two archived 40 N·m GFRP repeats, guaranteeing an
ordered rate above 10 mm² per 100,000 cycles with one lost
image needs five scheduled images with common bow, six at
2 mm of drift per 100,000 cycles, and seven with independent
bow. Exact inverse thresholds cover every archived issue.
[Study](successors/gfrp-drift-cadence-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-drift-cadence-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-drift-cadence-verification.json)

With one missing image at 4 mm of modeled bow, six scheduled
checkpoints guarantee 6.664 mm² per 100,000 cycles of ordered
GFRP growth contrast. Seven raise the shared floor to 11.580,
the same floor as all eight. Both 40 N·m repeats keep their
own observed elapsed cycle counts.
[Study](successors/gfrp-rate-cadence-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-rate-cadence-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-rate-cadence-verification.json)

Three images preserve the archived GFRP reversal with every image
present at 4 mm modeled bow. Six shared checkpoints cover any one
omission across both 40 N·m repeats. Losing the first two images
erases the certificate even when eight were scheduled.
[Study](successors/gfrp-reversal-cadence-v1/README.md) ·
[Findings](docs/results/2026/11-27/gfrp-reversal-cadence-findings.md) ·
[Verification](docs/results/2026/11-27/gfrp-reversal-cadence-verification.json)

Joint spatial constraints leave 301 compatible fixed-rate camera
prefixes unchanged. Relative to continuous bounded drift, the
catalogue narrows 21 later intervals. The earliest positive cycle
stays unchanged at every retreat allowance.
[Study](successors/gfrp-joint-prefix-v1/README.md) ·
[Findings](docs/results/2026/11-26/gfrp-joint-prefix-findings.md) ·
[Verification](docs/results/2026/11-26/gfrp-joint-prefix-verification.json)

The GFRP evidence handoff reads all 28 AE-05 pair bounds for the
DEM_02 archive. Intermediate images leave all 147 initial-to-issue
intervals unchanged. At 0.25 mm of allowed retreat per transition,
the first positive result is at 682, 932 or 5,902 cycles under
shared shift, bounded drift or independent shifts, respectively.
[Study](successors/gfrp-prefix-area-v1/README.md) ·
[Findings](docs/results/2026/11-26/gfrp-prefix-area-findings.md) ·
[Verification](docs/results/2026/11-26/gfrp-prefix-area-verification.json)

Across 120 three-inspector absence patterns in the simulated NASA
panel, both three and four votes preserve all 40 flawed referrals.
With missing votes unresolved, three votes leave all 40 clean sites
indeterminate. Four votes leave 7–14. Recalibrating each available
panel changes no held-out flags.
[Study](successors/pod-missing-readings-v1/README.md) ·
[Findings](docs/results/2026/11-25/pod-missing-readings-findings.md) ·
[Verification](docs/results/2026/11-25/pod-missing-readings-verification.json)

In the simulated NASA panel, a 1% calibration budget per site
reduces false site referrals from five to one at the any-vote rule.
Requiring two votes keeps one false referral and all 40 flawed sites.
Requiring three keeps all 40 and has zero false referrals.
Exact training optimization of reading order gives no held-out gain
over printed order for the three-vote rule.
[Study](successors/pod-site-quorum-v1/README.md) ·
[Findings](docs/results/2026/11-25/pod-site-quorum-findings.md) ·
[Verification](docs/results/2026/11-25/pod-site-quorum-verification.json)

The [held-out site threshold study](docs/results/2026/11-25/pod-crossed-review-findings.md)
uses a crossed worked example from NASA. At the 1% calibration budget,
a common threshold flags 386 of 400 flawed readings and five of 400
unflawed readings. Inspector-specific thresholds flag 385 flawed and
eight unflawed readings on the same sites.
[Verification](docs/results/2026/11-25/pod-crossed-review-verification.json)

The [likelihood-ratio and exposure-ceiling study](docs/results/2026/11-25/gate-likelihood-findings.md)
resolves 748 of 814 open ideal binary-gate targets. Raw risk supplies
274 new exclusions and uniform designs supply 474 new existence
certificates. Of these designs, 214 use shorter total exposure than
the registered ceiling. Sixty-six decisions remain unresolved.
[Verification](docs/results/2026/11-25/gate-likelihood-verification.json)

The [adaptive-exposure successor](docs/results/2026/11-25/adaptive-gates-derivation.md)
proves that feedback, early stopping and randomized exposures preserve
all 37,976 earlier target exclusions. A joint exposure and gate bound
adds ten exclusions in the same 41,472-role grid.
[Findings](docs/results/2026/11-25/adaptive-gates-findings.md) ·
[Verification](docs/results/2026/11-25/adaptive-gates-verification.json)

The [gate-affinity successor](successors/gate-affinity-v1.0.2/README.md)
tightens all836finite sufficient gate budgets through a Bernoulli root-coordinate
bound. Its [findings](docs/results/2026/11-21/gate-affinity-findings.md) retain
2,672certified grid roles versus1,038previously,and824unresolved roles.
For reference exposure10^8and10%error,the218raw-existence pairs now have
sufficient counts between8.66million and403.57million. Exact theorem brackets
are not optimal actual gate counts or physical sensor specifications. Both
refused input/adapter versions remain and the frozen mathematics is reused.

The [split-exposure successor](successors/split-exposure-v1/README.md) proves
that increasingly fine independent binary gates recover ideal count testing risk
at a fixed reference exposure. It adds finite sufficient gate bounds for all
836 previously certified raw-count target roles. The
[findings](docs/results/2026/11-21/split-exposure-findings.md) retain all 41,472
frozen gate-grid decisions: 1,038 existence certificates, 37,976 impossibilities
and 2,458 unresolved cases. Reference exposure and hypothesis-specific expected
detected photons are explicit. Conservative sufficient counts, sometimes enormous,
do not establish exact optimal budgets or physical sensor feasibility.

The [binary-gate successor](successors/binary-gate-v1/README.md) now bounds
saturated one-bit-per-pixel readout uniformly over fixed exposure schedules.
All576known Gaussian pairs cannot reach10%equal-prior error with100gates;
the smallest necessary gate count certified at10%is8866. Its
[findings](docs/results/2026/11-21/binary-gate-findings.md) retain8640target
roles and1728threshold cards. Necessary counts supply no sufficient gate
budget,physical time,photon resource,measured sensor or detection guarantee.

The [photon-affinity study](successors/photon-affinity-v1/README.md) now bounds
binary equal-prior error for all576ideal image pairs under an authored Poisson
count channel. At100expected full-white photons per pixel,all576pairs cannot
meet10%error;at100million,the counts are322impossible,218with ideal-count
classifier existence and36inconclusive. Its
[findings](docs/results/2026/11-20/photon-affinity-findings.md) retain all6912
target decisions and separate arithmetic. Radiometry,real noise,physical width,
composite parameter identification and native detector performance remain open.

The [Gaussian sampling study](successors/gaussian-sampling-v1/README.md) now
retains576 infinite-tail forward rasters and576 pair comparisons. All ideal
pixel vectors differ,while414 pairs have identical DN arrays;all288 pairs
with authored transverse-variance matching remain digitally equal. Its
[findings](docs/results/2026/11-19/gaussian-sampling-findings.md) distinguish
ideal separation,quantization and deterministic error boxes,with crop losses
and continuum moments explicit. Finer independent intervals and four exact
phase replays pass. Physical optics,width and noise coverage remain unvalidated.

The additive [area-sampling study](successors/area-sampling-v1/README.md)
integrates new analytic rectangles through a declared box PSF and finite pixels.
All 18 width/contrast triples give identical ideal and quantized images despite
fourfold width differences; fixed-contrast controls distinguish all 18 triples.
Phase changes the frozen threshold diagnostic in 44 of 360 parameter groups.
Its [findings](docs/results/2026/11-19/area-sampling-findings.md) retain all
1,548 cases and independent exact pixel/score reconstruction. This establishes
conditional sampling ambiguity and diagnostic phase effects, with no physical
optical calibration, crack-width or detection-quality validation.

The additive [pixel-replication study](successors/pixel-replication-v1/README.md)
now shows that changing digital representation alone changes the frozen visual
flags: 80 of 256 source cases become 107, 151 and 152 under lossless factors
2, 4 and 8. Its [findings](docs/results/2026/11-18/pixel-replication-findings.md)
separate the length scale from the three-pixel component-area filter. A control
normalizing both preserves all 920 eligible case/factor geometries; 26 cases
lack usable scale/configuration metadata. This is representation invariance,
without new optical information, detector-quality or physical-size validation.
The original API, thresholds, packets and negative study results remain unchanged.

The additive [identity-bound successor](successors/identity-bound-v1/README.md)
refuses foreign/unknown telemetry component or configuration before scoring the
target. Matched evidence retains the frozen detector behavior; original negative
study results and the historical API remain unchanged.

No installation or runtime dependencies are required (CPython 3.11–3.14).
From the repository root:

```sh
PYTHONPATH=src python3 -m reflight_inspection --root . --case examples/case-v2.json --model results/main-v2/model.json --output /tmp/ae07-packet.json
python3 -m unittest discover -s tests/unit
python3 scripts/replay_original.py
python3 scripts/study.py replay main-v2
python3 scripts/analyze.py main-v2 --check
python3 scripts/deliver.py --check
python3 scripts/export_v2.py --check
python3 scripts/verify.py
python3 scripts/splits.py pilot threshold calibration test
python3 scripts/source_export_v2.py
```

The CLI example is deliberately incomplete: its packet preserves occlusion and
missing coverage. `--root` confines referenced image/telemetry files. Only ASCII
P2 PGM is supported; convert other formats outside this workbench and preserve
original provenance in your own approved process. JSON case metadata includes
asset/component/configuration/material, image acquisition and calibration,
telemetry units/timestamps, causal service/replacement history, procedure
reference and ground-truth uncertainty. A template packet links every finding
to an image region/hash. Missing scale yields no physical size estimate.

[Method](docs/references/method.md) defines scores, comparators, matching,
denominators, calibration and confidence intervals. [Data decision](docs/decisions/data-acquisition.md)
records the pre-model public-data audit and the synthetic boundary.
[Acceptance](docs/references/acceptance.md) maps every spec gate and backlog item.
[Thesis](reports/thesis.md), [detector card](model_cards/detector-v2.json),
[evidence card](data_cards/synthetic-v2.json) and [counterexamples](reports/main-v2/counterexamples.json)
are the standalone delivery. [Integration](docs/references/integration.md)
describes the file boundary for an existing maintenance evidence workflow.
The [GFRP integration note](docs/references/integration-gfrp-v1.md) covers
the later projected-area evidence handoff.

The [strict reference-noise audit](successors/pod-affine-reference-noise-audit-v1/README.md)
requires all registered checkpoints and fixed references before running the
archived audit.

Frozen protocols and exact source/input bindings live in `experiments/`.
`results/` retains all attempts and compressed full packets; `reports/` separates
detection, calibration, referrals and packet completeness. FND-01 envelopes in
`results/contracts-v2/` can be consumed by AI-01/02/03 without importing a sibling.
Run `scripts/check_contracts.py --contracts-repo PATH` with an existing FND-01
validator environment; this optional validation dependency is not installed here.

The synthetic benchmark does not establish physical defect detection, POD/a90/95,
human time savings, production suitability or aviation approval. A qualified
reviewer study and representative specimen campaign are separate future work.
No providers, hardware, databases or purchased compute are used. Storage Guard
precluded fresh installation; source-export evidence is identified separately.

Version 0.1.1 uses `ae07-main-v2`, correcting a localization/packet error in v1:
unflagged region proposals no longer count as emitted findings. Original code,
pilot/main ledgers, packets and analyses remain reproducible through the bounded
`source-v1.tar.gz` snapshot. V2 reuses the same test evidence and all thresholds;
it is a corrected replay, not an independent confirmation. The candidate fails
the 95% sensitivity target; it is not promoted as a useful detector.

Use CPython 3.14 for byte-identical analysis reproduction. Python 3.11 reproduced
the full ledger exactly but differed in a few analysis floating-point fields;
the failed strict check is preserved in the verification evidence. Original
`export.py`/`source_export.py` are retained source-bound tooling; use the `_v2`
commands above, which isolate corrected exports under `results/contracts-v2/`.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
