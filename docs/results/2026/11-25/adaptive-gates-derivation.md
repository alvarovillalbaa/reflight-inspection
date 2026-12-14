# Affinity bound for an adaptive binary sensor

Let P and Q denote the transcript distributions under two known fixed
intensity arrays. Each pixel has its own nonnegative exposure per gate.
The sum of its exposures along every outcome path is at most E, and
there are at most K gates. The same policy acts under both hypotheses.
Pad a stopped path with deterministic zero-exposure gates.

## Adaptive affinity

At history h define the conditional affinity a(h) and the probability
kernel W by

    a(h) = sum over y of sqrt(P(y | h) Q(y | h))
    W(y | h) = sqrt(P(y | h) Q(y | h)) / a(h).

For the registered positive intensities and finite exposures, a(h) is
positive on common histories. Multiplying along a path h and summing
over paths gives the transcript affinity A as the expectation of the
product of the a(h) under W. Thus any lower bound on that product along
every history is a lower bound on A. A common random seed can be
included as the first observation, with affinity one.

The inherited gate-only lower bound applies to every a(h). The
inherited raw-count lower bound also transfers. Conditional on an
ideal Poisson count at exposure E, the event positions on [0,E]
are independent uniform positions under either hypothesis. A simulator
can therefore use each pixel's ideal count to draw an entire event
stream and reveal the thresholded counts over whatever intervals the
policy requests. All requested intervals remain inside [0,E]. The
resulting transcript is obtained from raw counts by a common randomized
map. Neither total variation nor statistical discrimination can improve
under that map. [Earlier gate proof](../../../../successors/binary-gate-v1/reference.md)

## Spending both resources

Let m be a positive lower bound on pixel intensity over both arrays.
Let Dᵢ be the squared difference of their square-root intensities at
pixel i, and let Dᵤ bound the sum of these differences from above.
The angle of a Bernoulli square-root probability vector has derivative
with respect to square-root intensity v given by

    dθ/dv = sqrt(t · h(tv²))
    h(z) = z / (exp(z) − 1).

Since h decreases, the angle difference is at most
sqrt(t · h(tm) · Dᵢ). The chord inequality 1 − cos(x) ≤ x²/2 gives
1 − aᵢ(t) ≤ Dᵢ f(mt)/(2m), where f(z) = z²/(exp(z) − 1).

The positive maximizer r of f is inherited. For 0 < z ≤ r,
the logarithmic derivative g is nonnegative and strictly below 1/z.
Its derivative is strictly below −1/z².

    g(z) = 2/z − 1/(1 − exp(−z))
    g′(z) = −2/z² + 1/(4 sinh(z/2)²)
    f″(z)/f(z) = g′(z) + g(z)² < 0

So F(z) = f(min(z,r)), with F(0) = 0, is concave and
nondecreasing. Take a verified upper bound C on f(r) and set
η = C Dᵤ/(2m). The registered pairs have η < 1. The one-pixel log
loss obeys −log(aᵢ) ≤ (1 − aᵢ)/(1 − η), by integrating 1/(1 − x)
from zero to x = 1 − aᵢ.

On every history, Jensen's inequality applied separately to each
pixel gives sum over j of f(m tᵢⱼ) ≤ K F(mE/K). Combining the gate
product with the normalized geometric-mean kernel gives the second
term in the bound below. The first comes from the independent raw
Poisson counts and affinity under a common randomized map.

    −log(A²) ≤ min(E Dᵤ, K Dᵤ F(mE/K) / (m(1 − η))).

For equally likely known alternatives, total variation satisfies
TV ≤ sqrt(1 − A²) and optimal error is (1 − TV)/2. The target
α is impossible if the displayed exponent bound is strictly
below −log(4α(1 − α)). The registered numerical proof uses this
strict comparison and directed arithmetic. This rendering clarifies
the notation in the frozen protocol explanation. Its assumptions,
model and conclusions are the same.
[Frozen explanation](../../../../successors/adaptive-gates-v1/README.md)
