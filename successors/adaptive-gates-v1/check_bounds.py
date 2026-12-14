"""Audit the matched grid with an independent exponential lower bound."""

import csv
import io
from fractions import Fraction as Q
from functools import cache

from inputs import EXISTS, IMPOSSIBLE, UNRESOLVED, matching_rows, need, record


def minimum(image):
    A = 1<<image['axis_bits']
    contrast = Q(image['definition']['contrast'])
    assert contrast.denominator==1
    denom = 255*A*A
    lower = denom
    pixels = 0
    for y0,y1 in image['axes']['y']:
        for x0,x1 in image['axes']['x']:
            assert 0<=x0<=x1<=A and 0<=y0<=y1<=A
            lower = min(lower,240*A*A-int(contrast)*x1*y1)
            pixels += 1
    return Q(lower,denom),pixels


@cache
def exp_lower(z):
    """Enclose exp(z) from below with small-argument powers on an integer grid."""
    grid = 1<<192
    term = total = grid
    tiny = z/16
    for k in range(1,25):
        term = (term*tiny/k).__floor__()
        total += term
    for _ in range(4):
        total = total*total//grid
    return Q(total,grid)


def verify(p, result, raw, inputs):
    parent,images,constant,previous,ancestor = inputs
    image_checks = {im['index']:minimum(im) for im in images}
    need(all(n==p['pixels_per_image'] for _,n in image_checks.values()),'every source image pixel')
    minima = [min(image_checks[i][0] for i in pair['indices']) for pair in parent['pairs']]
    need(minima==result['pair_minimum_intensity_lower'],'independent pixel minima')
    rootlo,_ = map(Q,constant['root_bounds'])
    cap = Q(constant['sharp_scalar_constant_bounds'][1])
    thresholds = result['risk_exponent_thresholds']
    prior_audit = record.original('audit')
    for key,threshold in thresholds.items():
        alpha = Q(key)
        prior_audit.log_interval(2*alpha*(1-alpha),[2*t for t in threshold])
    tape = csv.DictReader(io.StringIO(raw.decode('ascii')))
    checked = exponential_checks = 0
    last_resources = None
    for (index,pair,E,K,alpha,old,reasons),child in zip(matching_rows(p,parent,previous,ancestor),tape,strict=True):
        need((int(child['row']),int(child['pair']),int(child['E']),int(child['K']),child['alpha'],child['prior_status'])
             == (index,pair,E,K,alpha,old),'independently matched source role')
        need(child['prior_reasons']=='|'.join(reasons),'all inherited reasons survive')
        D = Q(parent['pairs'][pair]['distance_interval'][1])
        m = minima[pair]
        F,L = (Q(child[k]) for k in ('F_upper','squared_affinity_exponent_upper'))
        z = m*E/K
        if (pair,E,K) != last_resources:
            if F<cap:
                need(z<rootlo and F>0 and (exp_lower(z)-1)*F>=z*z,'separate envelope enclosure')
                exponential_checks += 1
            else:
                need(F>=cap,'saturating envelope')
            last_resources = pair,E,K
            last_bounds = F,L
        else:
            need((F,L)==last_bounds,'same resource bound across risk targets')
        theta = cap*D/(2*m)
        need(0<=theta<1,'correct logarithm denominator sign')
        exponent = min(D*E, K*D*F/(m*(1-theta)))
        grid = 1<<p['cutoff_upper_bits']
        need(exponent<=L<exponent+Q(1,grid) and (L*grid).denominator==1,'exponent directed rounding')
        ruled = L < thresholds[alpha][0]
        expected = IMPOSSIBLE if ruled or old==IMPOSSIBLE else old
        need(not (old==EXISTS and ruled) and child['new_obstruction']==str(int(ruled))
             and child['status']==expected and expected in (IMPOSSIBLE,EXISTS,UNRESOLVED),'verified strict inequality')
        checked += 1
    need(checked==result['counts']['grid_decisions'],'independent grid coverage')
    return {'status':'PASS','counts':result['counts'],'freeze_sha256':result['freeze_sha256'],
            'pixel_minimum_checks':sum(n for _,n in image_checks.values()),'exponential_checks':exponential_checks,
            'threshold_checks':len(thresholds),'grid_checks':checked,'physical_validation':False}
