"""Directed rational enclosures for the authored Poisson information channel."""
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt


def outward(lo, hi, bits):
    s = 1 << bits
    return F((lo*s).__floor__(), s), F((hi*s).__ceil__(), s)


@lru_cache(None)
def root(x, bits=96):
    x = F(x)
    if x < 0:
        raise ValueError('nonnegative root domain')
    s = 1 << bits
    n = isqrt((x.numerator*s*s)//x.denominator)
    return F(n,s), F(n if n*n*x.denominator == x.numerator*s*s else n+1,s)


def gray(row):
    s = 1 << row['axis_bits']
    contrast = int(row['definition']['contrast'])
    return [(F(240*s*s-contrast*x[1]*y[1],255*s*s),
             F(240*s*s-contrast*x[0]*y[0],255*s*s))
            for y in row['axes']['y'] for x in row['axes']['x']]


def distance(first, second):
    lo = hi = F(0)
    for a,b in zip(first,second,strict=True):
        ar,br = (root(a[0])[0],root(a[1])[1]), (root(b[0])[0],root(b[1])[1])
        near = max(F(0), ar[0]-br[1], br[0]-ar[1])
        far = max(abs(ar[0]-br[1]),abs(ar[1]-br[0]))
        lo += near*near
        hi += far*far
    return lo,hi


@lru_cache(None)
def expminus(x):
    x = F(x)
    if x < 0:
        raise ValueError('nonnegative exponent argument')
    if x == 0:
        return F(1),F(1)
    if x >= 128:
        return F(0),F(1,1<<128)
    y, squarings = x, 0
    while y > F(1,8):
        y /= 2
        squarings += 1
    total = term = F(1)
    for k in range(1,65):
        term *= -y/k
        total += term
    next_term = term*(-y)/65
    lo,hi = outward(min(total,total+next_term),max(total,total+next_term),160)
    for _ in range(squarings):
        lo,hi = outward(lo*lo,hi*hi,160)
    return max(F(0),lo),min(F(1),hi)


def bounds(d, photons):
    if photons < 0 or not 0 <= d[0] <= d[1]:
        raise ValueError('positive information/exposure domain')
    al = expminus(photons*d[1]/2)[0]
    ah = expminus(photons*d[0]/2)[1]
    upper_root = root(1-al*al)[1]
    lower = al*al/(2*(1+upper_root))
    risk = outward(lower,ah/2,80)
    return [str(al),str(ah)],[str(risk[0]),str(risk[1])]


def decision(interval, target):
    lo,hi = map(F,interval)
    if not 0 <= lo <= hi <= F(1,2):
        raise ValueError('binary risk enclosure domain')
    return 'TARGET_IMPOSSIBLE' if lo > F(target) else 'IDEAL_COUNT_CLASSIFIER_EXISTS' if hi <= F(target) else 'UNRESOLVED'
