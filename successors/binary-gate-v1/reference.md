# An exposure-uniform binary-gate information limit

Last updated: 2026-11-21

The unchanged Gaussian crop supplies positive normalized linear intensities u.
The new authored readout is Y=1{N>=1},N~Poisson(lambda*u). Thus its zero
probability is exp(-lambda*u). This threshold-one binary law follows from
Eq12–13 in [Yang et al.](https://arxiv.org/pdf/1106.0954),sectionII-C;
sectionII-D also discusses independent frames. We use no prototype data,
spatial oversampling,estimation performance or physical exposure calibration
from that paper. Our exposures need not conserve a fixed total photon budget.

For a single pixel the square-root probability vector is
r(u)=(exp(-lambda*u/2),sqrt(1-exp(-lambda*u))). Its squared speed is
lambda^2/[4*(exp(lambda*u)-1)]. For lambda=0 the law is constant;for
lambda>0 and u>=m>0 the speed is at most sqrt(C*)/(2m),where
C*=sup(x>0)x^2/(exp(x)-1). The function tends to zero at both ends.
Its derivative has the sign of g(x)=(2-x)exp(x)-2. Since
g'(x)=(1-x)exp(x),there is exactly one positive root x*in(1,2),
and C*=x*(2-x*) there. This is the sharp scalar speed constant;
the following whole-image bound is generally conservative.

The chord is no longer than the path. For single-pixel affinity a,
2(1-a)=||r(u)-r(v)||^2<=C*(u-v)^2/(4m^2).
For interval endpoints choose delta>=|u-v| and m<=min(u,v).
Summing yields theta>=C*/8*sum(delta/m)^2. The finite product
inequality product(1-z_i)>=1-sum(z_i),z_i=1-a_i in[0,1],gives
one-image affinity at least b=max(0,1-theta). Every prescribed exposure
can differ across pixels and gates;each independent gate obeys the same
bound,so their joint affinity is at least b^K. Hypothesis-dependent or
adaptive schedules are outside this derivation.

For equal priors the optimal error is(1-TV)/2;see Eq44 in
[Nielsen2014](https://arxiv.org/pdf/1401.4788). Cauchy–Schwarz gives
TV<=sqrt(1-A^2). Therefore

```
R* >= (1-sqrt(1-b^(2K)))/2.
b^(2K)>4*alpha*(1-alpha) => R*>alpha for every exposure schedule.
```

No Cramer–Rao or unbiased-estimator argument is used to bound binary error.
At the first integer K where this certificate ceases to exclude a target,
only a necessary gate budget has been reached. Neither classifier existence,
the exact optimal gate count,nor physical feasibility follows. Any common
hypothesis-independent processing of these binary outputs preserves the
lower error bound. The old DN rounding and raw count channels stay separate.

Primary arithmetic encloses exp(x) by a positive Taylor partial sum plus
the first omitted term divided by1-x/(n+2),for0<=x<=2. Bisection
certifies opposite signs at the root endpoints before evaluating the
decreasing function x(2-x) on(1,2). Each pixel contribution rounds upward
on a128bit grid. Repeated squaring rounds both endpoints outward at
128,192,256bits;any undecided comparison stays unresolved. Integer
doubling/bisection searches only this numerical certificate. Risk display
uses a certified upper square root and stable positive quotient,rounded
downward to80bits. For zero lower intensity the theorem is unsupported.

The separate audit validates the proposed constant bracket,all589824pixel
endpoint pairs,the exact dyadic contribution sums,all power enclosures,
every target decision and both threshold boundary inequalities. It does not
import primary arithmetic or search. It shares source Gaussian enclosures,
the probability theory and ordinary rational/integer arithmetic. No formal
proof checker,independent source raster recomputation,measured sensor or
physical defect/POD validation is claimed. Native thresholds,images,labels,
packets and earlier negative results remain unchanged.
