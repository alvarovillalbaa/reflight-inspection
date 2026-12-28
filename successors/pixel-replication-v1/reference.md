# Reference-grid geometry under lossless block replication

The source consists of 256 previously exposed 32 by 32 P2 surrogate images.
These are digital arrays, not optical measurements. For integer k, replace each
sample by a constant k by k block. The image has k times as many pixels per axis
and the declared pitch becomes p/k; field of view and information are unchanged.
This construction does not represent a new camera, optical resolving power,
interpolation, blur or independent specimen. Descendants retain source lineage.

Every histogram multiplicity and threshold-mask component area is multiplied by
k². The median and mean contrast are unchanged. Four-connected source components
remain four-connected blocks with no new edge connection between diagonally
touching source components. Bounding cell-edge coordinates multiply by k.
An extent L pixels at pitch p consequently becomes kL at p/k, with the same
image-plane bounding extent. This is not a physical crack-length statement.

The frozen feature uses `min(1,L/18 * mean_contrast/80)` after discarding components
with fewer than three pixels. Replication changes its length term and can admit
original one/two-pixel components. Normalizing length alone leaves that area
effect. The second control uses `L*p'/p_ref` for length and requires
`area*(p'/p_ref)^2 >= 3`. For p'=p_ref/k it preserves both the source filter and
source score, including saturation. No claim is made for arbitrary resampling,
changing field of view, unknown/anisotropic calibration or new optical signals.

The reference pitch is the common authored 0.0005 m/pixel metadata value, treated
as its exact binary64 real. Quotients by k are exact rationals. A missing scale,
calibration reference or matching image configuration makes the metric controls
unavailable rather than inventing metrology. Other source incompleteness, OOD
and quality limitations remain; neither metadata nor this arithmetic authenticates
a physical calibration. Source identity admission precedes all feature extraction.

The native visual threshold is reused unchanged. No labels enter either kernel
or its decisions, and no sensitivity, probability calibration or detection/POD
improvement is inferred. Only feature and flag invariance are tested. Region
extents include all filtered candidates, not emitted packet findings. Native
packets and historical detection outcomes are not rewritten.

The separate audit constructs the arrays by inverse coordinate indexing and
segments them by scan-line union-find. A histogram median and exact rational
contrast/score provide a second arithmetic path. Display-score comparison uses
the predeclared absolute tolerance; a threshold closer than that guard stays
unresolved in the independent sign check. Shared identity admission, JSON byte
encoding and the written score/geometry definitions are explicit dependencies.
Computational agreement is neither a formal proof nor physical validation.
