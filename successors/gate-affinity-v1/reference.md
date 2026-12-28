# Bernoulli affinity at fixed reference exposure

Last updated: 2026-11-21

Use the preceding split-exposure channel unchanged:known intensity vectors
a,b in[0,1],equal priors,uniform Nindependent threshold-one Poisson gates,
and fixed full-white reference exposure E. Each per-gate zero probability
is exp(-E*u/N). No new photon samples,labels,physical radiometry or native
classifier enter. The earlier raw-information and necessary-gate exclusions
remain valid. Their mathematical certificates are reused in place.

## Root-coordinate contraction

Write a Bernoulli square-root vector as
`(sqrt(P(0)),sqrt(P(1)))=(cos(theta),sin(theta))`,where
`theta(u)=acos(exp(-t*u/2))`,t=E/N. Its pair affinity is
`cos(theta(a)-theta(b))`. For v=sqrt(u),

```
dtheta/dv = sqrt(t)*sqrt(h(t*v^2)),
h(z)=z/(exp(z)-1), h(0)=1.
```

The function h decreases:its derivative numerator is
`exp(z)*(1-z)-1`,whose derivative is `-z*exp(z)<0` and whose value at0is0.
For M>=max(a,b),integrating the derivative therefore gives
`abs(delta_theta)>=sqrt(t*h(t*M))*abs(sqrt(a)-sqrt(b))`.
The relation extends continuously at zero intensity. Also
`cos(x)<=exp(-x^2/2)` for abs(x)<pi/2,because tan(x)>=x for x>=0.
Tensorizing over all pixels and all Ngates gives

```
rho_binary <= exp(-E*D*h(E*M/N)/2),
D=sum_i(sqrt(a_i)-sqrt(b_i))^2,
R_binary <= rho_binary/2.
```

The last inequality follows directly from min(p,q)<=sqrt(p*q) and the
equal-prior Bayes-error expression. The result is a sufficient classifier-
existence bound. It does not evaluate exact binary Bayes risk or implement
that classifier. Uninformative identical pixels contribute zero to D;
adding any number of them within the same intensity cap leaves this bound
unchanged. The old whole-image collision sum would grow with those pixels.

Use the accepted lower bound on D and the new upper bound on M. The new
grid risk upper is the minimum of this bound and the old collision upper,
so no previous grid certificate is discarded. The accepted raw lower bound
and exposure-uniform necessary-gate cards still supply impossibilities.
This proof concerns uniform common schedules only;it does not optimize
actual Bayes risk or arbitrary/adaptive schedules.

## Finite sufficient theorem thresholds

For error target alpha,the exact affinity-bound criterion is
`E*Dlower*h(E*Mupper/N)>=C`,where `C=2log(1/(2alpha))`.
The inequality `h(z)>=max(0,1-z/2)` holds for all z>=0. For z<2 it is
equivalent to `s*cosh(s)>=sinh(s)`,s=z/2;the difference is zero at0and has
derivative `s*sinh(s)>=0`. For z>=2the right side is nonpositive.

If q=E*Dlower>Cupper,then
`max(1,ceil(q*E*Mupper/(2*(q-Cupper))))` is a finite sufficient seed.
The primary strengthens its exponential h lower by this exact linear lower,
including when exponential subtraction is unresolved at very tiny z.
Bisection keeps certified theorem-insufficient lower and theorem-sufficient
upper counts;an arithmetic gap stops with a valid bracket. Monotonicity of
the true h proves the bracket without a carried search trace. An adjacent
bracket identifies this particular conservative theorem threshold,not the
optimal actual gate budget. A failed theorem criterion is not an actual
testing impossibility. No strict raw-affinity margin stays explicitly typed.

The primary bounds target logarithms using120positive atanh terms after
range reduction by powers of two. A geometric tail bounds the omitted terms;
the result rounds outward to96bits. The independent audit verifies the log
interval through two independently bounded exponentials,instead of sharing
the logarithm series. For h,the primary uses the pinned alternating exponential
series;the audit uses the separate positive series/reciprocal/directed squaring.
Exponential-derived h bounds round outward to96bits and may be strengthened
by the exact rational linear lower;risk uppers round outward to80bits.

The primary derives source maximum intensities from separated dyadic axes.
The audit enumerates all589,824pixel intervals with integer numerators and
checks both maximum endpoints. The earlier Gaussian integration,raw-distance,
raw-risk,necessary-gate and collision proofs remain pinned evidence;they are
not regenerated as new independent source data or physical confirmation.

[Nielsen's abstract](https://arxiv.org/abs/1401.4788) describes standard
Bayes-error/affinity bounding mechanisms. [Yang et al.'s abstract](https://arxiv.org/abs/1106.0954)
describes threshold-one binary Poisson sensing and estimator CRLB results.
Those abstracts are context;no CRLB is treated as a testing certificate.
The contraction argument above is local algebra,without a literature-novelty
claim. Shared source,Fraction arithmetic,IO and written theory are explicit;
this is not a formal proof checker or independent human review.
