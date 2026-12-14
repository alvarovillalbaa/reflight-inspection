# Limits of adaptive binary exposure

Each of two known images gives fixed linear intensity (u_i) at each
pixel. A gate of exposure (t) records whether a Poisson count of mean
(t u_i) is nonzero. A policy may choose the next exposure at each pixel
after observing earlier gates, use a common random seed, or stop early.
Across every realized path it must use at most (K) gates and exposure
at most (E) per pixel. (E) is the hypothetical expected count of a
unit-intensity pixel, summed over gates. Equal prior probabilities and
equal error costs are inherited. [One-bit sensor model](https://doi.org/10.3390/s16111961) ·
[Prior equal-exposure study](../gate-affinity-v1.0.2/README.md)

## Why both previous obstructions transfer

With ideal photon counting, a raw Poisson count for exposure (E)
can be given independent uniform event positions on ([0,E]).
Conditional on the total count this law is the same under either
hypothesis. A hypothesis-independent simulator then plays the
adaptive experiment using each pixel's own exposure clock, revealing
only whether each successive interval contains an event. The cap
keeps all queries within those clocks. Thus the raw-count experiment
can reproduce any registered adaptive transcript. Any earlier
impossibility from raw counts still holds.

For conditional one-gate laws (p(y|h)) and (q(y|h)) at past history
(h), let (A(h)=sum_ysqrt{p(y|h)q(y|h)}). Normalize their geometric
mean by (A(h)) to define a probability kernel on outcomes. Expanding
the product of conditionals gives the full transcript affinity as
the expectation of the product of the (A(h)) under this kernel.
Any pathwise lower bound on the product therefore lower-bounds
affinity. The prior one-gate uniform lower bound applies at every
history, so its (K)-gate impossibilities also apply after feedback.
Zero-exposure padding accounts for stopping. A random seed can be
included in the transcript because its law is identical under both
hypotheses. [Prior gate-only bound](../binary-gate-v1/reference.md)

## Joint exposure and gate bound

Let (m) lower-bound all intensities in both images. Let (D_i)
be the squared difference of the two square-root intensities at
pixel (i), with (D_U) an upper bound on their sum. The Bernoulli
square-root probability vector is an angle on a unit circle.
Its derivative with respect to square-root intensity gives

    1 − affinity_i(t) ≤ D_i f(mt)/(2m)
    f(z) = z²/(exp(z)−1), f(0) = 0.

The chord bound follows from (1-cos(x)le x^2/2) and the
decreasing ratio (z/(exp(z)-1)). Let (r) be the unique positive
maximum of (f), and (C) a certified upper bound on (f(r)).
The function (F(z)=f(min(z,r))) is concave and nondecreasing.
For (0<zle r), the logarithmic derivative
((log f)'=2/z-1/(1-exp(-z))) lies in ([0,1/z)).
Also ((log f)''=-2/z^2+1/(4sinh^2(z/2))<-1/z^2).
Adding the squared logarithmic derivative proves strict concavity
before (r). Its derivative at (r) is zero, permitting the
constant continuation.

Put (eta=C D_U/(2m)<1). Then
(-log(operatorname{affinity}_i)le (1-operatorname{affinity}_i)/(1-eta)).
Jensen's inequality applied to each pixel over every realized path
gives (sum_j f(m t_{ij})le K F(mE/K)). Using conditional independence
within each gate and the geometric-mean kernel above gives

    −log(A_transcript²) ≤ min(E D_U, K D_U F(mE/K)/(m(1−η))).

The first term follows from affinity under the raw-count simulation.
If the right hand side is strictly below (-log(4alpha(1-alpha))),
the affinity-to-total-variation inequality forces the equal-prior
Bayes error above (alpha). This only rules out targets. An
accepted uniform design remains admissible in the broader policy class.

The primary obtains (m) from separable image axes and bounds (F)
using a positive Taylor partial sum. An independent audit checks
the individual pixels, uses a range-reduced exponential series with
directed integer powers, and checks every strict risk comparison.
The audit shares the stated theorem and pinned raw-image distance
and gate-only certificates. The study uses synthetic intensities.
Physical exposure, real noise and actionable detection probability
remain outside this mathematical channel.

Replay `run.py replay --freeze-sha256 HASH` using the externally
pinned freeze digest in the
[verification](../../docs/results/2026/11-25/adaptive-gates-verification.json).
