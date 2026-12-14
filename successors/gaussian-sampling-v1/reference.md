# Infinite-tail image formation and what survives digitization

Last updated: 2026-11-19

The parent [box-PSF derivation](../area-sampling-v1/reference.md) gives exact
finite-support width/contrast aliases. This new model reuses its three pairs
(1/8,240),(1/4,120),(1/2,60),with product30,all three lengths,four phases and
both orientations. Coordinates are pixel pitches and linear-gray DN. No
physical crack opening,pixel scale,lens,noise or radiometry is identified.

## Gaussian pixel integral

For variance v>0,let g_v(t)=exp(-t^2/(2v))/sqrt(2*pi*v),and let Phi be its CDF.
An antiderivative H(t)=t*Phi(t/sqrt(v))+sqrt(v)*phi(t/sqrt(v)) satisfies
H'=Phi and H(-t)=H(t)-t. The occupancy of interval[l,r] in pixel[j,j+1] is

```
A_j=H(j+1-l)-H(j-l)-H(j+1-r)+H(j-r).
```

The standard Gaussian/error-function definitions and power series were
inspected in [NIST DLMF7.2](https://dlmf.nist.gov/7.2) and
[DLMF7.6](https://dlmf.nist.gov/7.6). They are mathematical references,not a
camera-response calibration or newly acquired optical dataset. Here the
integral is derived with a rational kernel in X=t^2/(2v):

```
H(t)=t/2+v/sqrt(2*pi*v)*K(X),
K(X)=1+sum_(n>=1) (-1)^(n-1)*X^n/[n!*(2n-1)].
```

For X<64,the primary256-term sum has an alternating next-term remainder;
the tail terms are decreasing by that index. Exact rational summation avoids
cancellation loss. Machin pi bounds and integer-square-root brackets enclose
the positive normalizer. H is rounded outward to2^-80 pixel units. For X>=64,
`max(t,0)<=H(t)<=max(t,0)+sqrt(v)*exp(-X)/sqrt(2*pi)`.
Since v<=4 and the positive exp series proves exp(64)>2^90,the registered
2^-80 pad is conservative. Thus numerical far-tail bounding does not delete
the Gaussian's physical model tail. Axis bounds are intersected with the
proved probability domain[0,1],not normalized to the finite crop.

The audit instead sums exp(-X) and its integral separately,uses384 terms up
to X<80,another pi identity,and Decimal100 sqrt proposals checked by exact
integer quadratic inequalities. exp(80)>2^114 supports its2^-112 far-tail pad.
All finer axis and pixel intervals must nest inside the primary ones. This
shares the Gaussian equations and rational arithmetic;no formal proof or
empirical reference camera is asserted.

The two-dimensional deficit is D*A_x*A_y. The exact infinite-plane flux is
D*w*L. A32x32crop captures less than this with an explicitly bounded loss;
the old compact-support conservation equality is not transferred or enforced
by renormalization. Quantization is nearest DN,ties upward. A pixel receives
a DN only when both bounds agree;unresolved intervals produce no midpoint
raster. Hashes identify row-major uint8 values,not original PGM bodies.

## Unknown blur and continuous moments

The fixed scheme has Gaussian variance V on both axes. In the matched scheme
the transverse variance is V-w^2/12 while longitudinal variance stays V.
This is an authored anisotropic PSF alternative,not a fitted physical lens.
The transverse normalized deficit is the distribution of an independent
uniform[-w/2,w/2] plus Gaussian(v). Its variance is v+w^2/12 and fourth cumulant
is -w^4/120. Equal-flux pairs in the matched scheme therefore have identical
continuous second moments,but different fourth cumulants. The longitudinal
profile is common. Convolution with the continuous unit pixel aperture adds
variance1/12 and fourth cumulant-1/120 before sampling. The discrete cropped
DN array does not automatically inherit recoverable continuous moments.

Those identities establish a difference between ideal continuous profiles
under the stated family. They do not prove that a finite quantized image
identifies width,PSF,contrast or a physical crack. No moment is estimated from
the raster or passed to native features. Finite pixel separations are checked
separately rather than inferred from the continuum identity.

## Error boxes and observation channel

Each complete prequantization raster pair has an enclosed L-infinity distance
D. Independent closed per-pixel error boxes of radius epsilon overlap exactly
when D<=2epsilon. The reported decisions use certified bounds:lower>2epsilon
proves DISJOINT,upper<=2epsilon proves OVERLAP,otherwise UNRESOLVED. These are
authored deterministic allowances,not distributions,coverage or a second
quantization-error charge. Quantized raster equality is a separate channel:
different ideal images may give identical DN values. All pixels and all pairs
remain in the denominator,with one-sided threshold semantics unchanged.

No statement here establishes real-camera MTF,shot/read noise,contrast
identifiability,physical resolution,POD/a90/95,detector sensitivity,calibrated
probability,reviewer success,maintenance release or flight authority. Original
images,labels,splits,detectors,packets,failures and negative findings remain.
