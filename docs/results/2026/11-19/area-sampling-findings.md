# Finite pixel integration, phase and a width/contrast ambiguity

AE-07 adds an explicit image-formation model before the unchanged native visual
diagnostic. In this authored model, widths differing fourfold can produce exactly
the same ideal samples and quantized image when contrast is unknown. Separately,
subpixel phase changes the diagnostic threshold crossing in 44 of 360 registered
parameter groups. These are mathematical and software results, not observations
of physical defects or a detector-quality qualification.

The [protocol](../../../../successors/area-sampling-v1/protocol.json),
[inputs](../../../../successors/area-sampling-v1/inputs.json),
[derivation](../../../../successors/area-sampling-v1/reference.md),
[source binding](../../../../successors/area-sampling-v1/source-binding.json)
and all scientific code were locally frozen before the first complete matrix.
This is not external preregistration: native code, thresholds and prior outcomes
were already exposed. No new specimen, measurement or empirical holdout is added.

## Conditional image formation and exact equalities

A dark rectangle on a 240-DN linear background passes through an authored
separable uniform-box PSF and unit-pixel area integration, then nearest-DN
quantization with ties upward. Width, length, phase and PSF width are in pixel
pitches; no physical length conversion is supplied. Gamma, noise, scattering,
occlusion, illumination variation and measured optics are outside this model.

At transverse phase 1/2, the following rectangles and their transverse blurred
supports fit inside the same pixel for box widths 0, 1/4 and 1/2:

| Width in pixel pitches | Contrast in DN | Width × contrast |
| --- | --- | --- |
| 1/8 | 240 | 30 |
| 1/4 | 120 | 30 |
| 1/2 | 60 | 30 |

Each common length, blur and orientation therefore gives identical full ideal
rasters, quantized bytes and native diagnostics. All 18 triples pass, with 36
literal pair equalities checked by the independent implementation. Holding
contrast at 240 instead yields three distinct ideal and quantized rasters in
each of the 18 matched controls. That removes this particular equality; it
does not establish global width recovery. The ambiguity is proved for this
finite-support imaging family, not for every real camera or optical PSF.

## Phase and blur diagnostics

The main matrix has 1,440 cases: five widths, three lengths, three contrasts,
four PSF widths, four phases and two axis orientations. The additional alias
and fixed-contrast cohorts contain 54 cases each. At each blur, the 360 main
cases cover the same geometry/contrast/phase/orientation levels.

| PSF box width | Cases | Native visual flags | Phase groups | Groups changing flag | Groups changing score |
| --- | --- | --- | --- | --- | --- |
| 0 | 360 | 172 | 90 | 20 | 68 |
| 1/2 | 360 | 152 | 90 | 16 | 68 |
| 1 | 360 | 124 | 90 | 4 | 70 |
| 2 | 360 | 84 | 90 | 4 | 52 |

Across the 360 phase groups, 44 change the threshold diagnostic and 258 change
the native score. Counts are properties of these authored parameter levels;
they are not sensitivity, POD, population probabilities or a universal monotonic
blur law. All 774 V/H transpose raster, score and threshold controls agree.

A postcapture worked example uses width 1/2, length 16, contrast 64 and zero
blur. At phase 0 the transverse deficit splits into two 16-DN columns, below
the native 24-DN dark-pixel mask: score 0.0. At phase 1/2 it occupies one
32-DN column: score 0.3555555556, above the frozen visual threshold
0.3145833333. Both ideal and quantized total deficits equal 512 DN·pixel².
Only phase changes. The diagnostic box is an image-plane proposal, not an
emitted localized finding or a crack-opening measurement.

## Verification and retained limits

The [first study](../../../../successors/area-sampling-v1/results/study.json)
retains all 1,548 cases with no numerical failures. The
[independent audit](../../../../successors/area-sampling-v1/results/audit.json)
uses piecewise-linear trapezoidal integration rather than the primary
positive-part quadratic integral. It reconstructs 99,072 axis weights and
1,585,152 ideal/quantized pixel pairs. All 1,548 ideal integrated deficits equal
contrast × width × length exactly. Per-pixel quantization error is at most
1/2 DN; the largest absolute quantized total-deficit error is 28 DN·pixel².
Quantization does not preserve total deficit in general.

Union-find independently reconstructs 1,104 candidate scores, including 5,520
exact binary64 rounding steps and final decimal rounding under the declared
normal-score domain. No fitted score tolerance is used. Both implementations
share the written imaging and native score semantics; neither is a formal proof
assistant or an independent physical model.

Twenty-seven development controls per runtime and four complete byte-exact
phase replays pass Python 3.11/3.12. Twelve specific complete-report mutations
are refused; six FND artifacts are admitted and 18 payload/schema/path mutations
are refused. [Analysis](area-sampling-analysis.json),
[cases](area-sampling-cases.csv), [phase groups](area-sampling-phase-groups.csv),
[blur counts](area-sampling-blur-summary.csv) and
[alias controls](area-sampling-alias-groups.csv) retain every displayed value.
The [owner receipt](area-sampling-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-19/area-sampling-verification.json)
bind preservation, runtime and presentation checks.

Native verification preserves 26 unit controls per runtime, the 1,280-row and
1,280-packet main-v2 replay, all 432 split cases and 55,296 cross-split pixel
comparisons. Packet checks retain 325 incomplete and 640 out-of-domain packets,
166 decimal size checks and three tamper refusals. Sixteen native FND envelopes
and three native FND tamper refusals pass. The earlier 1,024-row replication
analysis and original failed synthetic sensitivity target remain unchanged.
Byte-identical native analysis is checked on Python 3.14.7; the historical
cross-interpreter analysis failure is preserved.

Storage Guard fails (11.9 GiB free at start versus 34.0 GiB required). No
environments, source-tree copies, archived original pilot/main source replay or
new gitless network-denied export/fresh-install proof is created. The archived
replay script extracts and copies trees, so that required check remains pending;
raw preservation of old files is not a fresh replay. All new rasters stay in
memory. No original image, label, split, detector, threshold, packet or negative
result is modified, and no geometry or label enters native feature extraction.

The next evidence needed is independently characterized camera response,
optical transfer, contrast and physical scale, followed by representative
specimens and qualified independent review with uncertainty-aware inference.
No physical detection, crack width, optical resolution, calibration, human-time
savings, maintenance release or flight authority is established. Recovered
laptop data remains unmerged; the broader research goal remains active.
