"""Exact rational Gaussian integrated primitive and outward finite pixels."""
from fractions import Fraction as F
from functools import lru_cache
import math

BITS = 80
SCALE = 1 << BITS


def outward(value, bits=BITS):
    scale = 1 << bits
    return (value*scale).__floor__(), (value*scale).__ceil__()


@lru_cache(None)
def pi_bounds():
    def atan(x):
        value = sum(((-1)**n*x**(2*n+1)/F(2*n+1) for n in range(48)), F(0))
        next_value = value+x**97/97
        return value, next_value
    a, b = atan(F(1, 5)), atan(F(1, 239))
    return 16*a[0]-4*b[1], 16*a[1]-4*b[0]


@lru_cache(None)
def normalizer(variance):
    if not 0 < variance <= 4:
        raise ValueError('Gaussian variance domain')
    lo, hi = [2*p*variance for p in pi_bounds()]; scale = 1 << 160
    a = math.isqrt((lo.numerator*scale*scale)//lo.denominator)
    b = math.isqrt((hi.numerator*scale*scale)//hi.denominator)+1
    return F(scale, b), F(scale, a)


@lru_cache(None)
def primitive(t, variance):
    t, variance = F(t), F(variance)
    if not 0 < variance <= 4:
        raise ValueError('Gaussian primitive domain')
    x = t*t/(2*variance)
    if x >= 64:
        base = max(t, F(0)); return outward(base)[0], outward(base+F(1, SCALE))[1]
    total, term = F(1), x
    for n in range(1, 257):
        if n > 1:
            term *= -x*F(2*n-3, n*(2*n-1))
        total += term
    next_term = term*(-x)*F(511, 257*513)
    a, b = min(total, total+next_term), max(total, total+next_term)
    lo, hi = normalizer(variance)
    if a < 0:
        raise ValueError('Gaussian primitive positive-kernel bound')
    return outward(t/2+variance*a*lo)[0], outward(t/2+variance*b*hi)[1]


@lru_cache(None)
def axis(left, right, variance, size):
    if not left < right or size < 1:
        raise ValueError('positive interval and pixel count')
    weights = []
    for j in range(size):
        a, b, c, d = [primitive(t, variance) for t in [j+1-left, j-left, j+1-right, j-right]]
        lo = max(0, a[0]-b[1]-c[1]+d[0]); hi = min(SCALE, a[1]-b[0]-c[0]+d[1])
        if lo > hi or hi-lo > 8:
            raise ValueError('axis probability enclosure/width')
        weights.append([lo, hi])
    return weights


def raster(wx, wy, contrast, background):
    denominator = SCALE*SCALE; gray, pixels, unresolved = [], [], 0
    for y in wy:
        for x in wx:
            lo, hi = background*denominator-contrast*x[1]*y[1], background*denominator-contrast*x[0]*y[0]
            a, b = (2*lo+denominator)//(2*denominator), (2*hi+denominator)//(2*denominator)
            if not 0 <= lo <= hi <= background*denominator:
                raise ValueError('gray enclosure domain')
            gray.append((lo, hi)); pixels.append(a if a == b else None); unresolved += a != b
    return gray, pixels, unresolved


def separation(first, second):
    lower = upper = index = 0
    for j, (a, b) in enumerate(zip(first, second, strict=True)):
        lo = max(0, a[0]-b[1], b[0]-a[1]); hi = max(abs(a[0]-b[1]), abs(a[1]-b[0]))
        if lo > lower:
            lower, index = lo, j
        upper = max(upper, hi)
    shift = 2*BITS-40; lo, hi = lower >> shift, -((-upper) >> shift)
    return [lo, hi], index
