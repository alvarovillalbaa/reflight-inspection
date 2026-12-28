"""Rational all-exposure chord bound and necessary binary-gate certificates."""
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt


def expplus(x, terms=96):
    x = F(x)
    if not 0 <= x <= 2 or terms < 4:
        raise ValueError('positive Taylor domain')
    total = term = F(1)
    for k in range(1, terms+1):
        term *= x/k
        total += term
    tail = term*x/(terms+1)/(1-x/(terms+2))
    return total, total+tail


@lru_cache(None)
def constant():
    lo, hi = F(1), F(2)
    for _ in range(80):
        mid = (lo+hi)/2
        el, eh = expplus(mid)
        if (2-mid)*el > 2:
            lo = mid
        elif (2-mid)*eh < 2:
            hi = mid
        else:
            raise ValueError('root sign unresolved before prescribed precision')
    return {'root_bounds': [str(lo), str(hi)],
            'sharp_scalar_constant_bounds': [str(hi*(2-hi)), str(lo*(2-lo))]}


def gray(row):
    unit = 1 << row['axis_bits']
    c = int(row['definition']['contrast'])
    return [(F(240*unit*unit-c*x[1]*y[1],255*unit*unit),
             F(240*unit*unit-c*x[0]*y[0],255*unit*unit))
            for y in row['axes']['y'] for x in row['axes']['x']]


def theta(first, second, c_upper, bits=128):
    scale = 1 << bits
    total = 0
    for a, b in zip(first, second, strict=True):
        if not 0 < a[0] <= a[1] or not 0 < b[0] <= b[1]:
            return None
        delta = max(abs(a[1]-b[0]), abs(b[1]-a[0]))
        m = min(a[0], b[0])
        total += (c_upper*delta*delta*scale/(8*m*m)).__ceil__()
    return F(total, scale)


def power(base, exponent, bits):
    base = F(base)
    if not 0 <= base <= 1 or type(exponent) is not int or exponent < 0:
        raise ValueError('probability power domain')
    scale = 1 << bits
    a = (base*scale).__floor__()
    b = (base*scale).__ceil__()
    lo = hi = scale
    n = exponent
    while n:
        if n & 1:
            lo = lo*a//scale
            hi = (hi*b+scale-1)//scale
        a = a*a//scale
        b = (b*b+scale-1)//scale
        n >>= 1
    return F(lo, scale), min(F(1), F(hi, scale))


def compare(base, gates, target):
    alpha = F(target)
    if not 0 < alpha < F(1,2) or type(gates) is not int or gates < 1:
        raise ValueError('gate/target domain')
    cutoff = 4*alpha*(1-alpha)
    for bits in [128,192,256]:
        lo, hi = power(base, 2*gates, bits)
        if lo > cutoff:
            return 'TARGET_IMPOSSIBLE_ALL_EXPOSURES', [str(lo),str(hi)], bits
        if hi <= cutoff:
            return 'BOUND_NOT_EXCLUDING', [str(lo),str(hi)], bits
    return 'UNRESOLVED_ARITHMETIC', [str(lo),str(hi)], bits


def risk_lower(square_affinity):
    q = F(square_affinity)
    if not 0 <= q <= 1:
        raise ValueError('affinity domain')
    s = 1 << 128
    x = 1-q
    n = isqrt(x.numerator*s*s//x.denominator)
    upper = F(n if n*n*x.denominator == x.numerator*s*s else n+1,s)
    value = q/(2*(1+upper))
    return str(F((value*(1<<80)).__floor__(),1<<80))


def threshold(base, target, cap=1<<80):
    if base == 1:
        return {'status':'INFINITE_NECESSARY_GATES','last_excluded':None,'first_not_excluded':None}
    low, high = 0, 1
    while compare(base,high,target)[0] == 'TARGET_IMPOSSIBLE_ALL_EXPOSURES':
        low = high
        if high == cap:
            return {'status':'SEARCH_CAP','last_excluded':low,'first_not_excluded':None}
        high = min(2*high,cap)
    if compare(base,high,target)[0] != 'BOUND_NOT_EXCLUDING':
        return {'status':'UNRESOLVED_ARITHMETIC','last_excluded':low,'first_not_excluded':high}
    while high-low > 1:
        mid = (low+high)//2
        decision = compare(base,mid,target)[0]
        if decision == 'TARGET_IMPOSSIBLE_ALL_EXPOSURES':
            low = mid
        elif decision == 'BOUND_NOT_EXCLUDING':
            high = mid
        else:
            return {'status':'UNRESOLVED_ARITHMETIC','last_excluded':low,'first_not_excluded':high}
    return {'status':'CERTIFICATE_THRESHOLD','last_excluded':low,'first_not_excluded':high}
