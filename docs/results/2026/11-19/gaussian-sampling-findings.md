# Gaussian tails do not guarantee digital width information

All576 registered raster pairs have certified different ideal pixel values,
yet414 pairs give exactly identical quantized DN arrays. All288 pairs under
the authored transverse-variance match have identical DN arrays. This is an
authored forward-model result,not physical crack-width or camera validation.

## Complete comparison

All three exposed equal-flux width/contrast pairs,three lengths,four phases
and both orientations remain. Four base variances and two schemes produce
576 rasters,192 triples and576 comparisons. Fixed blur is common on both
axes. Matched blur uses transverse variance V-w^2/12 while longitudinal
variance stays V;this is an authored alternative,not a camera fit.

The table gives the smallest certified ideal-distance lower bound and
largest upper bound across72 pairs per row,rounded outward to12 decimals.
These are finite-matrix ranges,not uncertainty or confidence intervals.

| Scheme | Base variance | Pairs | Equal DN arrays | Distinct DN arrays | Ideal distance range (DN) |
| --- | --- | ---: | ---: | ---: | --- |
| FIXED_GAUSSIAN | 1/16 | 72 | 6 | 66 | [0.000609292450, 1.104494237004] |
| FIXED_GAUSSIAN | 1/4 | 72 | 36 | 36 | [0.025297885271, 0.552321665729] |
| FIXED_GAUSSIAN | 1 | 72 | 44 | 28 | [0.012976780813, 0.102208734443] |
| FIXED_GAUSSIAN | 4 | 72 | 40 | 32 | [0.001708519554, 0.014124112200] |
| TRANSVERSE_VARIANCE_MATCHED | 1/16 | 72 | 72 | 0 | [0.000058504682, 0.097383349995] |
| TRANSVERSE_VARIANCE_MATCHED | 1/4 | 72 | 72 | 0 | [0.000068111451, 0.010535290206] |
| TRANSVERSE_VARIANCE_MATCHED | 1 | 72 | 72 | 0 | [0.000020795934, 0.000639430017] |
| TRANSVERSE_VARIANCE_MATCHED | 4 | 72 | 72 | 0 | [0.000000766141, 0.000023128302] |

All pixels have a certified nearest-DN value;none uses an interval midpoint.
Uint8 hashes identify numerical row-major rasters,not original image bytes.
No new raster files or native features/packets are produced.

| Authored prequantization error radius per pixel (DN) | Disjoint pairs | Overlapping pairs | Unresolved |
| --- | ---: | ---: | ---: |
| 0 | 576 | 0 | 0 |
| 1/4 | 42 | 534 | 0 |
| 1/2 | 18 | 558 | 0 |
| 1 | 0 | 576 | 0 |

Independent closed ideal-intensity boxes overlap iff D_infinity<=2epsilon.
These allowances are deterministic sensitivities,not photon/read-noise
distributions,calibrated coverage or a second quantization-error charge.
A difference below one DN alone does not imply digital equality;the complete
rounded arrays are actually compared.

## Tails and moments

Captured/lost flux bounds are retained against exact infinite-plane
contrast*w*length. The32x32crop is never renormalized and the parent's
compact-support conservation equality is not reused.

Continuous transverse variance is v+w^2/12 and fourth cumulant is -w^4/120.
The matched scheme equalizes continuous second moments but leaves different
fourth cumulants. No moment or width is estimated from the finite DN array.
Read the [derivation](../../../../successors/gaussian-sampling-v1/reference.md),
using the mathematical Gaussian definitions and series inspected in
[NIST DLMF7.2](https://dlmf.nist.gov/7.2) and
[DLMF7.6](https://dlmf.nist.gov/7.6);neither source calibrates a camera.

A [pre-matrix notation addendum](gaussian-sampling-notation-addendum.json)
clarifies that Phi/phi in the frozen background formula mean the standard
normal CDF/density. The explicit variance-v rational kernel and both
implementations already use that meaning. Frozen sources and outcomes stay
unchanged. A [navigation patch refusal](gaussian-sampling-navigation-attempt.json)
also remains as preparation evidence;it changed no file.

## Verification and scope

The independent exp/integral implementation imports no primary Gaussian or
study module. Its finer rational bounds nest inside36864 axis weights and
589824 ideal pixels. It reconstructs all DN digests,cropped fluxes,576 distances,
2304 error-box decisions and288 transpose controls. Both programs share the
Gaussian theory and rational arithmetic;no formal proof checker or independent
camera observation follows.

Twenty-four T2 controls per runtime and four exact study/audit replays pass
on Python3.11/3.12. Twelve whole-report corruptions are refused. Five derived
FND artifacts and15 structured producer/hash/unit refusals pass. Native
verification retains26 tests per runtime,1280 main-v2 runs/packets,325 incomplete
packets,166 Decimal size checks,640 out-of-domain packets and three claim
tamper refusals. The432-case split audit checks55296 cross-split pixel pairs.
Byte-exact native analysis uses the existing Python3.14 runtime;historical
cross-interpreter failures and original negative findings remain unchanged.

Archived original-source replay,network-denied source export and fresh
installation remain unexecuted under Storage Guard. No source image,label,
split,threshold,native feature or packet is modified by the new forward model.

- [Frozen protocol](../../../../successors/gaussian-sampling-v1/protocol.json),
  [first report](../../../../successors/gaussian-sampling-v1/results/study.json)
  and [audit](../../../../successors/gaussian-sampling-v1/results/audit.json).
- [Analysis](gaussian-sampling-analysis.json),[576 cases](gaussian-sampling-cases.csv),
  [36864 axis bounds](gaussian-sampling-axes.csv),[576 pairs](gaussian-sampling-pairs.csv),
  [2304 error boxes](gaussian-sampling-error-boxes.csv) and
  [eight groups](gaussian-sampling-groups.csv).
- [Native checks](gaussian-sampling-native.json),[owner verification](gaussian-sampling-verification.json)
  and [portfolio checkpoint](../../../../../docs/results/2026/11-19/gaussian-sampling-verification.json).

Independent optical transfer,radiometry,pixel scale,contrast and noise
characterization with representative specimens remain required. No physical
width,global image-family injectivity,resolution,POD/a90/95,detector sensitivity,
calibrated probability,reviewer success,maintenance release,flight clearance
or operating authority is established.

