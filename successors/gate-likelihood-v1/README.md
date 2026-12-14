# Likelihood-ratio risk for ideal binary inspection images

This successor reopens 814 unresolved roles from the earlier
adaptive-exposure grid. Each role compares two known fixed
intensity arrays with equal priors. The earlier grid gives the
pathwise budget E at each pixel and a maximum of K synchronized
gates. This study analyzes raw Poisson counts at E and a
constructive design with K uniform gates of exposure E/K.
[Adaptive predecessor](../../docs/results/2026/11-25/adaptive-gates-findings.md) ·
[Binary Poisson imaging context](https://arxiv.org/abs/1106.0954) ·
[Protocol](protocol.json)

## Error at the likelihood-ratio threshold

Write Y for the log likelihood of the second hypothesis divided
by the first. Choose the second hypothesis when Y > 0. If F₀
and F₁ are the distribution functions at zero under each
hypothesis, the equal-prior error is (1 − F₀(0) + F₁(0))/2.
Either decision for ties attains the same optimum risk.

For raw counts, pixel i contributes −E(bᵢ−aᵢ) plus a Poisson
count times log(bᵢ/aᵢ). Under either hypothesis the count's
rate is E times the corresponding intensity. For uniform
gates, write q = exp(−Eλ/K) for the empty probability and
p = 1−q for the click probability. Each bit contributes the
log ratio of the empty probabilities or the log ratio of the
click probabilities. The independent bits yield the mean,
variance and absolute central third moment of their sum.

The Berry–Esseen inequality bounds the CDF approximation
error by 0.56 times the sum of absolute central third moments
divided by variance to the power 3/2. For Bernoulli bits, an
absolute log-odds weight w gives a third moment
pq(p²+q²)|w|³, at most pq|w|³. For the raw counts, split each
Poisson variable into n independent equal-rate variables.
The centered third absolute moment of Poisson(θ) is
θ + O(θ²) as θ tends to zero, so the bound passes to the
same count law with third-moment sum ∑Eλ|log(b/a)|³.
For both channels this gives the simple bound
0.56 max |w| / standard deviation. The audit recomputes the
weighted third-moment sum directly.
[Berry–Esseen constant](https://www.mathnet.ru/eng/ia252)

Directed arithmetic carries the inherited pixel intervals into
the moments. The normal CDF uses an integrated exponential
series with an alternating remainder and a separate tail
enclosure. A common all-click transcript gives another lower
bound for deeply saturated uniform gates. Subtract the union
bound for any empty bit from one under each hypothesis and take
half the smaller resulting mass.
[Decimal arithmetic](https://docs.python.org/3/library/decimal.html)

## Reading a certificate

The ideal raw counts can simulate every admitted adaptive
transcript by drawing photon positions conditional on the
counts and exposing the requested intervals. A raw risk lower
bound above the target therefore excludes every such policy.
A uniform risk upper bound at or below the target supplies a
design that meets it. A uniform risk lower bound alone applies
to that uniform design. This distinction is essential for
saturated cases where unequal exposures or feedback may still
be useful.

The study uses synthetic images, known alternatives and ideal
Poisson statistics. Physical radiometry, unknown-defect
performance and maintenance release need separate evidence.

Replay with `run.py replay --freeze-sha256 HASH` using the
[verification receipt](../../docs/results/2026/11-25/gate-likelihood-verification.json).
