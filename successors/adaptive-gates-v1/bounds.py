"""Directed adaptive affinity bounds for the common image budget."""

from fractions import Fraction as Q
from math import ceil

from inputs import need


def darkest(image):
    A = 1 << image['axis_bits']
    contrast = Q(image['definition']['contrast'])
    x = max(v[1] for v in image['axes']['x'])
    y = max(v[1] for v in image['axes']['y'])
    return Q(240,255)-contrast*Q(x*y,255*A*A)


def round_up(value, bits):
    step = 1 << bits
    return Q(ceil(value*step),step)


def concave_upper(z, root_lower, cap, terms, bits):
    """Upper bound on the increasing concave envelope of x²/expm1(x)."""
    z = round_up(z,bits)
    if z>=root_lower:
        return cap
    total = term = Q(1)
    for i in range(2,terms+1):
        term *= z/i
        total += term
    return round_up(min(cap,z/total),bits)


def bounds(E,K,D,m,root_lower,cap,p):
    bits = p['cutoff_upper_bits']
    z = m*E/K
    F = concave_upper(z,root_lower,cap,p['positive_exponential_terms'],bits)
    theta = cap*D/(2*m)
    need(0<m<=1 and 0<=theta<1,'positive minimum and bounded maximum chord loss')
    # Bound negative log of squared affinity, using raw Poisson as another experiment.
    joint = K*D*F/(m*(1-theta))
    return F,round_up(min(D*E,joint),bits)
