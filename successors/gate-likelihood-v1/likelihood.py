"""Bound equal-prior likelihood-ratio risk without enumerating transcripts."""

from decimal import Decimal as D
from functools import cache
from fractions import Fraction as Q
from math import ceil, floor

from directed import Arithmetic, HALF, ONE, PI, ZERO, absolute, negate, square
from likelihood_source import need


def tail_point(math, x, final_term):
    """Phi(-x) by the integrated alternating exponential series at x <= 6."""
    term = (x,x)
    total = ZERO
    x2 = square(math,term)
    for n in range(final_term+1):
        total = math.subtract(total,term) if n%2 else math.add(total,term)
        factor = math.rational(2*n+1,2*n+1,2*(n+1)*(2*n+3))
        term = math.positive_product(math.positive_product(term,x2),factor)
    integral = (max(D(0),total[0]),math.add(total,term)[1])
    prob = math.subtract(HALF,math.quotient(integral,math.sqrt(math.scale(PI,D(2)))))
    return max(D(0),prob[0]),min(HALF[1],prob[1])


def tail(math, x, policy):
    six = D(policy['normal_tail_cutoff'])
    terms = policy['normal_series_odd_last_term']
    need(terms%2 and 2*terms>six*six,'alternating remainder decreases beyond the truncation')
    return (D(0) if x[1]>six else tail_point(math,x[1],terms)[0],
            tail_point(math,min(x[0],six),terms)[1])


def degree(slopes, common, math, last, audit):
    """Pixel mean, variance and a term of the third absolute moment sum."""
    distance = absolute(last)
    second = square(math,last)
    for probability,complement in slopes:
        weight = probability if complement is None else math.positive_product(probability,complement)
        variance = math.positive_product(weight,second)
        if audit:
            third = math.positive_product(variance,distance)
            if complement is not None:
                third = math.positive_product(third,math.add(square(math,probability),square(math,complement)))
        else:
            third = ZERO
        if audit and complement is not None:
            mean = math.add(math.product(probability,common[1]),math.product(complement,common[0]))
        else:
            mean = math.add(common[0],math.product(probability,last))
        yield mean,variance,third


def probability(math, intensity, time):
    zero = math.exp(negate(math.positive_product(intensity,time)))
    return math.subtract(ONE,zero),zero


def pixel_moments(math, first, second, time, audit):
    a,b = (math.rational(*card) for card in (first,second))
    change = math.subtract(b,a)
    if time is None:
        raw = math.subtract(math.log(b),math.log(a)) if audit else math.log(math.quotient(b,a))
        pixels = degree(((a,None),(b,None)),(negate(change),ZERO),math,raw,audit)
        return absolute(raw)[1],tuple(pixels)
    p,q = (probability(math,x,time) for x in (a,b))
    d = math.subtract(math.log(q[0]),math.log(p[0])) if audit else math.log(math.quotient(q[0],p[0]))
    c = negate(math.product(time,change))
    weight = math.subtract(d,c)
    return absolute(weight)[1],tuple(degree((p,q),(c,d),math,weight,audit))


def saturated_lower(math, pixels, time, count):
    # The common all-one transcript contributes to the sum of minimum masses.
    zero = [ZERO,ZERO]
    for pair,frequency in pixels.items():
        for which,card in enumerate(pair):
            empty = math.exp(negate(math.positive_product(math.rational(*card),time)))
            zero[which] = math.add(zero[which],math.scale(empty,D(frequency)))
    no_click = max(math.scale(mass,count)[1] for mass in zero)
    return max(D(0),math.positive_product(HALF,math.subtract(ONE,(no_click,no_click)))[0])


def risk(policy,pixels,exposure,gates,audit=False):
    math = Arithmetic(policy['audit_decimal_precision' if audit else 'decimal_precision'])
    count = D(exposure if gates is None else gates)
    time = None if gates is None else math.rational(exposure,exposure,gates)
    if time is not None and time[0]>=10:
        lower = saturated_lower(math,pixels,time,count)
        if lower>D('0.1'):
            return 'all_clicks',quantize(lower,HALF[1],policy)
    # Columns are the per-hypothesis signed mean, variance, third moment.
    sums = [[ZERO,ZERO,ZERO],[ZERO,ZERO,ZERO]]
    largest = D(0)
    for ((a,b),frequency) in pixels.items():
        if a==b and a[0]==a[1]:
            continue
        # Keep independent intensities even if their non-point enclosures coincide.
        support,rows = pixel_moments(math,a,b,time,audit)
        largest = max(largest,support)
        for total,values in zip(sums,rows,strict=True):
            for i,value in enumerate(values):
                total[i] = math.add(total[i],math.scale(value,D(frequency)))
    total_risk = ZERO
    b_e = Q(policy['berry_esseen_constant'])
    factor = math.rational(b_e.numerator,b_e.numerator,b_e.denominator)
    for which,(mean,variance,third) in enumerate(sums):
        variance = math.scale(variance,count)
        if variance[0]<=0:
            return 'normal_bound',quantize(ZERO[0],HALF[1],policy)
        sigma = math.sqrt(variance)
        side = negate(mean) if which==0 else mean
        need(side[1]>=0,'signed mean is nonnegative by relative entropy')
        distance = math.quotient(math.scale((max(D(0),side[0]),side[1]),count),sigma)
        ratio = (math.quotient(math.scale(third,count),math.positive_product(variance,sigma)) if audit else
                 math.quotient((largest,largest),sigma))
        error = math.positive_product(factor,ratio)[1]
        phi = tail(math,distance,policy)
        cdf = (max(D(0),math.down.subtract(phi[0],error)),min(D(1),math.up.add(phi[1],error)))
        total_risk = math.add(total_risk,cdf)
    lo,hi = math.scale(total_risk,D('0.5'))
    return 'normal_bound',quantize(lo,min(HALF[1],hi),policy)


def quantize(lo,hi,policy):
    scale = 10**policy['reported_probability_places']
    return floor(Q(lo)*scale),ceil(Q(hi)*scale)
