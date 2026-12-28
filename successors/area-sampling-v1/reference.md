# Pixel area sampling and a width/contrast ambiguity

The [replication study](../pixel-replication-v1/reference.md) changes only the
representation of already sampled images. Here a new authored continuous
rectangle passes through a declared optical point-spread function and finite
pixel integration before quantization. Old images, labels, splits, detector,
thresholds and negative results remain unchanged.

Coordinates are pixel pitches. A dark rectangular indication has width w,
length L and contrast D on a uniform linear-gray background b. No conversion
to physical length or radiometric calibration is supplied. The separable PSF
is a normalized uniform box of width B in each axis, with B=0 the sharp limit.
This is an analytically convenient imaging family, not a calibrated real lens,
material crack, gamma curve, photon model or physical defect observation.

## Exact image formation

For a one-dimensional interval [a,c], the blurred occupancy at coordinate x is
overlap([a,c],[x-B/2,x+B/2])/B when B>0. Its integral over pixel [j,j+1] is
computed from the positive-part quadratic primitive

```
J(x) = ((x-a+B/2)_+²-(x-a-B/2)_+²
       -(x-c+B/2)_+²+(x-c-B/2)_+²)/(2B)
W_j  = J(j+1)-J(j).
```

For B=0, W_j is direct interval overlap. Two-dimensional pixel gray is
b-D*W_x*W_y because both the rectangle and PSF are separable. All footprints
stay inside the field. Thus each axis has weights in [0,1] summing to its
interval length, and the total ideal deficit equals D*w*L exactly. Quantization
is nearest DN with ties upward; each pixel error is at most 1/2 DN. Quantized
total deficit need not equal the ideal integral.

The independent implementation integrates the piecewise-linear overlap profile
by exact trapezoids, splitting at every interval/box breakpoint. It does not
use the primary positive-part primitive. Every ideal and quantized pixel and
their serialized digests are reconstructed. No generated raster is stored.

## Why different widths can have identical samples

At transverse phase 1/2, put the whole rectangle-plus-box support inside one
pixel. That pixel's transverse weight is w, and all other transverse weights
are zero. Keeping D*w constant therefore preserves every ideal sample at any
fixed common length, blur and orientation.

The registered triples (w,D)=(1/8,240),(1/4,120),(1/2,60) all have product 30.
With B in {0,1/4,1/2}, even the widest support fits the same pixel; equality at
its boundary carries no extra area. The full ideal images, quantized bytes and
native diagnostics are identical although widths differ by fourfold. This is
an explicit noninjective subset of this finite-support forward family; it does
not assert that every physical camera/PSF has the same ambiguity. Ideal infinite
tails, known contrast or additional observations can change the inverse problem.

Holding contrast 240 across those three widths yields distinct images in the
registered control. This removes this particular equality; it does not prove
global width recovery under arbitrary blur, noise, illumination or shape.
Image-plane candidate extents are not promoted to crack-opening measurements.

Phase and optical blur can also redistribute identical integrated contrast
across pixels, changing the frozen 24-DN mask, component-area filter, score and
threshold crossing. This is not a sensitivity/POD estimate: all rectangles,
contrasts and PSFs are authored, not a physical population or new specimen set.

## Native arithmetic and interpretation

The detector receives only the quantized width/height/value array. Geometry
and any model truth stay outside feature extraction; no labels or packets are
passed. The readout is its diagnostic candidate features plus the unchanged
visual score/threshold comparison. Candidate regions remain diagnostic, not
emitted localized findings, calibrated probabilities or maintenance authority.

The audit labels components by union-find, not the native stack traversal.
It reconstructs the contrast and bounding-extent score using exact rational
nearest-even 53-bit binary64 rounding after each native arithmetic operation,
then exact decimal ties-to-even rounding to ten places and final binary
conversion. This accounts for native floating semantics without a fitted
tolerance or a midpoint decision. Score values in this matrix are normal and
well within the declared emulator domain; no general software-floating package
or formal proof assistant is claimed.

All transpose controls follow from the registered separable isotropic PSF and
axis-aligned geometry. They do not establish arbitrary crop/rotation invariance
of native ingestion or weaken any existing split/near-duplicate audit.

Physical optical transfer, exposure response, illumination, noise, acquisition
angle, pixel scale and defect/material geometry need independent observations.
These mathematical sample equalities and score changes establish no real crack
size, detector quality, confidence, POD/a90/95, human review success or flight
clearance. No hardware, operational inspection or physical validation occurs.
