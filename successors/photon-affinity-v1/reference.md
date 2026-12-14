# Poisson affinity and a conditional binary information limit

Last updated: 2026-11-20

The [parent model](../gaussian-sampling-v1/reference.md) supplies ideal gray
intervals on a32square crop,with background240DN. Assume linear radiometry
and independent counts K_i~Poisson(N p_i),where p_i=I_i/255. This is a new
authored observation channel,not a calibrated noise law. Infinite-plane
contrast flux is not total detected photons;the finite background is included.
No crop renormalization or conditioning on total counts occurs.

For scalar Poisson means lambda,mu,sum over k>=0 of the square root of their
probability masses. The exponential series gives
exp[-(lambda+mu)/2+sqrt(lambda*mu)]. Multiplication over independent pixels
therefore yields affinity A=exp(-N D/2),where
D=sum_i(sqrt(p_i)-sqrt(q_i))^2. This scalar identity is also listed as
hell.poisson[2] in [Pollard's mathematical notes,section1.7](https://www.stat.yale.edu/~pollard/Manuscripts%2BNotes/Beijing2010/Chap1_12July2010.pdf).
The cited neighboring point-process question is a draft;we use the scalar
series derivation above and finite products only.

Let TV=one half the sum of absolute differences of the two count laws.
The optimal equal-prior unit-cost binary error is R*=(1-TV)/2;see Eq44 in
[Nielsen2014](https://arxiv.org/pdf/1401.4788). Directly,
min(f,g)<=sqrt(fg) implies1-TV<=A. Cauchy-Schwarz on
|f-g|=|sqrt(f)-sqrt(g)|*(sqrt(f)+sqrt(g)) gives TV<=sqrt(1-A^2).
Together these yield

```
(1-sqrt(1-A^2))/2 <= R* <= A/2.
```

For D in[Dl,Du],use Al=exp(-N Du/2),Ah=exp(-N Dl/2).
A stable lower bound is Al^2/[2*(1+sqrt(1-Al^2))];upper is Ah/2.
If lower>alpha,no classifier on these counts can attain error<=alpha.
If upper<=alpha,the ideal-count Bayes classifier exists with error<=alpha.
Otherwise this bound is inconclusive. These are sufficient tests,not an exact
Bayes-risk calculation. There is no inference of three-class accuracy or a
uniform classifier under unknown blur/phase/contrast.

A common hypothesis-independent deterministic or randomized postprocessing
cannot improve optimal Bayes error:every downstream rule defines a rule on
the original counts. Thus the impossibility bound survives such processing;
the existence conclusion need not. The parent's equal deterministic DN arrays
are not asserted equal as photon-count distributions. A photon channel placed
after old DN quantization would be a different model.

Primary roots use integer quadratic brackets. Pixel root intervals yield
minimum and maximum squared separation;summing them gives D bounds. Reduced
exp(-x) uses an alternating64term series and next-term remainder;range reduction
squares intervals with directed dyadic rounding. For x>=128,e>2 gives the
conservative[0,2^-128] enclosure. Output risk bounds round outward to2^-80.

The separate audit evaluates endpoint differences as
(p-q)^2/(sqrt(p)+sqrt(q))^2. Decimal root proposals are checked by exact integer
inequalities;pixel contributions round outward to2^-160. A positive80term
exp(+x) series and geometric tail are inverted,then squared with directed
rounding. For x>=160 it uses[0,2^-160]. It reconstructs every source gray and
compares all2304affinity/risk roles and6912decisions using finer112bit risk
bounds. Source intervals and theory are shared;no formal proof is claimed.

The numeric intervals enclose forward arithmetic,not camera/model error or
confidence coverage. Full-white photons per pixel,linear DN,independence and
simple hypotheses are assumptions. Sensor gain,quantum efficiency,read noise,
material optics and specimens remain unmeasured. No native detector,packet,
physical width,POD,maintenance release or flight authority is validated.
