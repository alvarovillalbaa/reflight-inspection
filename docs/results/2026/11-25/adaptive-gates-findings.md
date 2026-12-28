# Binary sensor limits under adaptive exposure

Choosing each exposure after seeing earlier results leaves all
**37,976 previous impossibilities** in force. A joint exposure and
gate bound rules out **10 more** of the 41,472 matched decisions.
On every possible outcome path the policy can use up to the
registered number of gates and up to the registered exposure at each
pixel. The proof allows different exposures across pixels, early
stopping and randomized policies.
[Proof and model](adaptive-gates-derivation.md)

| Evidence on the matched grid | Uniform-exposure study | Adaptive-policy study |
| --- | ---: | ---: |
| Target impossible | 37,976 | 37,986 |
| A uniform design meets the target | 2,672 | 2,672 |
| Unresolved | 824 | 814 |

The ten new exclusions all use at most **one million gates** and **one
million full-white expected photons per pixel** across the gates.
Six rule out a 1% equal-prior error target and four rule out a 5% target.
The corresponding analytical lower bounds are approximately 1.013–1.497%
and 6.177%, respectively. These are known-pair decisions for specific
synthetic images. [Per-decision evidence](../../../../successors/adaptive-gates-v1/results/decisions.csv.gz)

An ideal raw count at the allowed exposure can reproduce any adaptive
binary transcript by drawing photon positions conditional on that count.
The original gate-only bound also applies to each conditional gate law.
The new joint bound uses the finite response of a binary pixel as
illumination increases. The increasing concave envelope of that response
caps the accumulated statistical separation along every exposure path.
This produces the ten extra exclusions where separate resource bounds
could leave both tests open.
[Prior fixed-exposure findings](../11-21/gate-affinity-findings.md)

The audit checked 589,824 pixel values for the bounds on minimum
intensity, 9,216 rational exponential inequalities and all 41,472
decision rows. Both scientific artifacts and the complete decision
tape replayed byte for byte on Python 3.11 and 3.12. These bounds
concern ideal Poisson gates and two known intensity arrays. Measured
radiometry, detector performance on unknown defects, physical gate
timing and inspection release remain open.
[Independent audit](../../../../successors/adaptive-gates-v1/results/audit.json) ·
[Verification](adaptive-gates-verification.json)
