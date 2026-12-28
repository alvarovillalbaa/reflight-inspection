"""Bernoulli angle contraction and rigorous scalar resource brackets."""
from fractions import Fraction as F
from functools import lru_cache
from math import ceil
import record

def outward(lo, hi, bits):
    s = 1 << bits
    return [F((lo*s).__floor__(), s), F((hi*s).__ceil__(), s)]

def maximum(row):
    A = 1 << row['axis_bits']
    c = F(row['definition']['contrast'])
    x, y = row['axes']['x'], row['axes']['y']
    assert x and y and 0 <= c <= 240
    assert all(len(v) == 2 and all(type(a) is int for a in v) and 0 <= v[0] <= v[1] <= A for v in x+y)
    lo = (240*A*A-c*min(v[1] for v in x)*min(v[1] for v in y))/(255*A*A)
    hi = (240*A*A-c*min(v[0] for v in x)*min(v[0] for v in y))/(255*A*A)
    assert 0 < lo <= hi < 1
    return [lo, hi]

@lru_cache(maxsize=3)
def target_constant(alpha):
    """Enclose2log(1/(2alpha));range-reduced positive atanh series."""
    x = 1/(2*F(alpha))
    assert x > 1
    powers = 0
    while x >= 2:
        x /= 2
        powers += 1
    def series(value):
        z = (value-1)/(value+1)
        square = z*z
        term, total = z, F(0)
        for j in range(120):
            total += term/(2*j+1)
            term *= square
        tail = term/(241*(1-square))
        return [2*total, 2*(total+tail)]
    a, b = series(x), series(F(2))
    return outward(2*(a[0]+powers*b[0]), 2*(a[1]+powers*b[1]), 96)

@lru_cache(maxsize=65536)
def contraction(z):
    z = F(z)
    assert z >= 0
    if not z:
        return [F(1), F(1)]
    linear = max(F(0), 1-z/2)
    a, b = record.arithmetic().expminus(z)
    if b >= 1:
        return [linear, F(1)]
    bounds = outward(max(F(0), z*a/(1-a)), min(F(1), z*b/(1-b)), 96)
    return [max(linear, bounds[0]), bounds[1]]

def risk(E, D, M, N):
    assert E >= 0 and D >= 0 and 0 < M <= 1 and type(N) is int and N > 0
    h = contraction(F(E)*M/N)
    exponent = F(E)*D*h[0]/2
    upper = record.arithmetic().expminus(exponent)[1]/2
    upper = outward(upper, upper, 80)[1]
    return {'contraction_interval': h, 'affinity_risk_upper': min(F(1, 2), upper)}

def threshold(E, D, M, alpha, maximum_steps=256):
    q, k = F(E)*D, target_constant(F(alpha))
    if q <= k[1]:
        return {'status': 'NO_CERTIFIED_STRICT_RAW_AFFINITY_MARGIN', 'lower_gate': None, 'upper_gate': None,
                'lower_contraction': None, 'upper_contraction': None, 'linear_seed_gate': None}
    seed = max(1, ceil(q*E*M/(2*(q-k[1]))))
    lower, upper = 0, seed
    assert q*contraction(F(E)*M/upper)[0] >= k[1], 'analytic linear seed must certify'
    for _ in range(maximum_steps):
        if upper-lower == 1:
            break
        mid = (lower+upper)//2
        h = contraction(F(E)*M/mid)
        if q*h[0] >= k[1]:
            upper = mid
        elif q*h[1] < k[0]:
            lower = mid
        else:
            break
    return {'status': 'FINITE_SUFFICIENT_THEOREM_BRACKET', 'lower_gate': lower, 'upper_gate': upper,
            'lower_contraction': None if lower == 0 else contraction(F(E)*M/lower),
            'upper_contraction': contraction(F(E)*M/upper), 'linear_seed_gate': seed}

def decision(old, upper):
    alpha = F(old['alpha'])
    combined = min(F(old['upper_risk_bound']), upper)
    assert not old['exclusion_reasons'] or combined > alpha
    status = 'TARGET_IMPOSSIBLE' if old['exclusion_reasons'] else 'UNIFORM_SPLIT_CLASSIFIER_EXISTS' if combined <= alpha else 'UNRESOLVED'
    return status, combined
