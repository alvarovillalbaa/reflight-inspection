# Fixed exposure, finite gates and testing information

Last updated: 2026-11-21

Let a,b be two finite known intensity vectors in [0,1], with equal priors and
unit error cost. The source uses I/255, including the 240-DN background.
E is the full-white expected photons per pixel across all gates. It is not
the expected total detected photons: those are E times sum(a) or sum(b).
For N uniform gates, X_hij~Poisson(E*u_hi/N) independently and B_hij=1{X_hij>=1}.
No clock,read noise,dark counts,dead time,afterpulsing or measured sensor is modeled.

## A coupling proof

For any fixed scalar schedule t_j>=0 with sum(t_j)=E, independent count totals
S_i=sum_j X_ij have law Poisson(E*u_i). Given S_i, allocations across gates are
multinomial with probabilities t_j/E independent of the hypothesis. Thus full
gated counts and their totals have the same optimal testing risk. E=0 is trivial.
Binary readout is a deterministic coarsening, so R_binary>=R_raw.

Apply an optimal raw-total test to Z_i=sum_j B_ij. In the natural count coupling,
Z=S whenever no pixel/gate receives two or more counts. Under hypothesis h,

```
P(Z != S) <= sum_ij P(X_hij>=2)
           <= (sum_j t_j^2)/2 * sum_i u_hi^2.
```

The second inequality follows pointwise from 1{k>=2}<=k(k-1)/2 and the Poisson
factorial moment. Differences in the test's two error indicators are bounded
by this event. Averaging the two hypotheses gives

```
0 <= R_binary(E,N)-R_raw(E) <= K_E/N,
K_E = E^2/4 * sum_i(a_i^2+b_i^2).
```

Consequently min(1/2,U_raw+K_upper/N) is a sufficient upper risk bound. The
existence statement uses a test on summed bits;it does not implement that test
in the native detector. At U_raw<alpha,ceil(K_upper/(alpha-U_raw)),at least1,
is sufficient. Its predecessor fails this bound,not necessarily the actual task.
An earlier necessary-gate certificate remains necessary at this fixed exposure;
raw lower>alpha excludes every possible splitting at the given E.

For arbitrary scalar schedules the same proof has sum_j t_j^2 in place of
E^2/N. Cauchy–Schwarz gives sum_j t_j^2>=E^2/N,with equality for uniform
splitting. This optimizes this collision union bound;it is not a proof that
uniform splitting minimizes exact binary Bayes risk.

## Limits and order

At each fixed finite E,the sandwich proves R_binary(E,N)->R_raw(E) as N grows.
Under integer refinement N->kN,OR of k subgate bits has the original gate law,
so refined risk cannot increase. No monotonicity for arbitrary adjacent N is
assumed. For strictly positive distinct finite vectors and any fixed N,
E->infinity saturates all bits and risk tends to1/2. Taking N->infinity first
recovers the raw channel;then E->infinity makes raw risk tend to0 because the
accepted square-root distance is positive. These iterated limits differ.

## Arithmetic and a worked control

The accepted Gaussian axes enclose separable nonnegative x and y on a dyadic
grid A=2^axis_bits. Gray endpoints are (240*A^2-c*x*y)/(255*A^2),where c is
contrast. The primary sums gray and squared gray using separability;the audit
enumerates each pixel and sums integer numerators and their squares. Both
round only the final moment endpoints outward to128bits. K and thresholds
then use exact fractions. No old Gaussian integral or raw-risk proof is rerun.

A one-pixel control with full-exposure Poisson means log(4),2log(4) has
one-gate error13/32. Two uniform gates give error11/32:the zero probabilities
per gate are1/2,1/4 and the binomial mass minima sum to11/16. Raw counts give
(13-2log(4))/32,strictly below both. Finite splitting can help while still
losing information. These are authored mathematical controls,not sensor data.

The threshold-one channel is consistent with the prior
[Yang et al. paper](https://arxiv.org/abs/1106.0954). Its oversampling/CRLB
discussion is context;our testing-risk result follows from the coupling above.
The Bayes-error/TV relation discussed by
[Nielsen](https://arxiv.org/abs/1401.4788) underlies the accepted parent bounds.
No estimator CRLB is promoted into a classification certificate.

The proof is mathematical and conditional. Arithmetic auditing shares source
axes,the model and standard-library rational/integer arithmetic. It is neither
a formal proof checker nor independent human or physical confirmation.
