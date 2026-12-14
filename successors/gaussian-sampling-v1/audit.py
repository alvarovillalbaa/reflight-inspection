"""Finer independent exp/integral Gaussian bounds and complete pixel readback."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from functools import lru_cache
import hashlib
from itertools import product, combinations
import time
import record

BITS = 112
SCALE = 1 << BITS


@lru_cache(None)
def pi_interval():
    result = []
    for x in [Q(1, 2), Q(1, 3)]:
        term, value = x, Q(0)
        for n in range(128):
            value += term/(2*n+1); term *= -x*x
        other = value+term/257; result.append((min(value, other), max(value, other)))
    return 4*sum(x[0] for x in result), 4*sum(x[1] for x in result)


@lru_cache(None)
def normalization(v):
    if not 0 < v <= 4:
        raise ValueError('audit variance domain')
    scale = 1 << 224; roots = []
    for p in pi_interval():
        q = 2*p*v; numerator = q.numerator*scale*scale; denominator = q.denominator
        with localcontext() as ctx:
            ctx.prec = 100
            n = int((Decimal(q.numerator)/Decimal(q.denominator)).sqrt()*scale)
        while n*n*denominator > numerator:
            n -= 1
        while (n+1)**2*denominator <= numerator:
            n += 1
        roots.append(n)
    return Q(scale, roots[1]+1), Q(scale, roots[0])


@lru_cache(None)
def primitive(t, v):
    t, v = Q(t), Q(v)
    if not 0 < v <= 4:
        raise ValueError('audit Gaussian primitive domain')
    x = t*t/(2*v)
    if x >= 80:
        base = max(t, Q(0)); return (base*SCALE).__floor__(), ((base+Q(1,SCALE))*SCALE).__ceil__()
    exp_sum, integral_sum, term = Q(0), Q(0), Q(1)
    for n in range(385):
        exp_sum += term; integral_sum += term/(2*n+1); term *= -x/(n+1)
    exp_bounds = [min(exp_sum,exp_sum+term),max(exp_sum,exp_sum+term)]
    integral_bounds = [min(integral_sum,integral_sum+term/771),max(integral_sum,integral_sum+term/771)]
    factor = normalization(v)
    lo = t/2+v*factor[0]*(exp_bounds[0]+2*x*integral_bounds[0])
    hi = t/2+v*factor[1]*(exp_bounds[1]+2*x*integral_bounds[1])
    return (lo*SCALE).__floor__(), (hi*SCALE).__ceil__()


@lru_cache(None)
def axis(left, right, v, size):
    out = []
    for j in range(size):
        # Integrate the two CDF differences over the pixel,using separate H values.
        h = [primitive(t,v) for t in [j+1-left,j-left,j+1-right,j-right]]
        lo = max(0,h[0][0]-h[1][1]-h[2][1]+h[3][0]); hi = min(SCALE,h[0][1]-h[1][0]-h[2][0]+h[3][1])
        if lo > hi:
            raise ValueError('audit axis interval')
        out.append([lo,hi])
    return out


def pixels(axes, contrast, background, bits):
    scale = 1 << (2*bits); intervals, dn = [], []
    for a in axes['y']:
        for b in axes['x']:
            low, high = background*scale-contrast*a[1]*b[1], background*scale-contrast*a[0]*b[0]
            intervals.append((low,high)); one, two = (2*low+scale)//(2*scale),(2*high+scale)//(2*scale)
            dn.append(one if one == two else None)
    return intervals,dn


def distance(first, second, bits):
    low = high = where = 0
    for i in range(len(first)):
        a,b = first[i],second[i]
        l = max(0,a[0]-b[1],b[0]-a[1]); h = max(abs(a[0]-b[1]),abs(a[1]-b[0]))
        if l > low:
            low,where = l,i
        high = max(high,h)
    shift = 2*bits-40
    return [low >> shift,-((-high) >> shift)],where


def verify(report, pin, study_pin):
    began = time.monotonic(); protocol = record.checked(pin); inputs = record.load(record.OWNER/protocol['parent_inputs'])
    if report['limits'] != protocol['limits'] or len(report['rows']) != 576 or len(report['pairs']) != 576:
        raise ValueError('scope/denominator mismatch')
    definitions = []
    for length,phase,orientation,v,scheme in product(inputs['lengths_exact'],inputs['phases_exact'],inputs['orientations'],protocol['base_variances'],protocol['schemes']):
        group = '|'.join([length,phase,orientation,v,scheme])
        for p in inputs['alias_width_contrast']:
            definitions.append({'group':group,'length':length,'phase':phase,'orientation':orientation,'base_variance':v,
                'scheme':scheme,'width':p['width_exact'],'contrast':p['contrast_DN_exact']})
    groups = {}; images = {}; fine_images = {}; rows = []; pixel_checks = 0; axis_checks = 0; transposes = {}
    for i,d in enumerate(definitions):
        supplied = report['rows'][i]
        if supplied['index'] != i or supplied['definition'] != d:
            raise ValueError('case identity/order')
        w,length,phase,v = map(Q,[d['width'],d['length'],d['phase'],d['base_variance']]); contrast = int(d['contrast'])
        c,size,background = Q(inputs['center_exact']),inputs['size_pixels'],int(inputs['background_DN_exact'])
        vt = v-w*w/12 if d['scheme']=='TRANSVERSE_VARIANCE_MATCHED' else v
        cross,along = axis(c+phase-w/2,c+phase+w/2,vt,size),axis(c-length/2,c+length/2,v,size)
        fine = {'x':cross,'y':along} if d['orientation']=='V' else {'x':along,'y':cross}
        coarse = supplied['axes']
        if set(coarse) != {'x','y'} or supplied['axis_bits'] != 80:
            raise ValueError('axis schema/scale')
        for name in ['x','y']:
            if len(coarse[name]) != size:
                raise ValueError('axis count')
            for old,new in zip(coarse[name],fine[name],strict=True):
                if len(old)!=2 or not all(type(x) is int for x in old) or not 0<=old[0]<=old[1]<=2**80 or old[1]-old[0]>8:
                    raise ValueError('axis coarse width/domain')
                if not old[0]*2**32<=new[0]<=new[1]<=old[1]*2**32:
                    raise ValueError('independent Gaussian enclosure mismatch')
                axis_checks += 1
        gray,dn = pixels(coarse,contrast,background,80); refined,fdn = pixels(fine,contrast,background,112)
        for old,new,first,last in zip(gray,refined,dn,fdn,strict=True):
            if not old[0]*2**64<=new[0]<=new[1]<=old[1]*2**64 or first is not None and first!=last:
                raise ValueError('pixel/quantization refinement mismatch')
            pixel_checks += 1
        missing = sum(x is None for x in dn); scale=1<<160
        flux = contrast*w*length; captured = [Q(sum(background*scale-b for a,b in gray),scale),Q(sum(background*scale-a for a,b in gray),scale)]
        lost = [max(Q(0),flux-captured[1]),flux-captured[0]]
        expected = {'index':i,'definition':d,'transverse_variance':str(vt),'longitudinal_variance':str(v),'axes':coarse,'axis_bits':80,
            'axes_sha256':record.digest([coarse['x'],coarse['y']]),
            'quantized_uint8_sha256':hashlib.sha256(bytes(dn)).hexdigest() if not missing else None,
            'unresolved_quantized_pixels':missing,'infinite_plane_flux':str(flux),'cropped_flux_bounds':list(map(str,captured)),
            'lost_flux_bounds':list(map(str,lost)),'ideal_transverse_variance_before_pixels':str(vt+w*w/12),
            'ideal_transverse_fourth_cumulant_before_pixels':str(-w**4/120),'moments_estimated_from_pixels':False}
        if supplied != expected:
            raise ValueError('full raster/flux/moment record mismatch')
        rows.append(expected); groups.setdefault(d['group'],[]).append(i); images[i]=(gray,dn); fine_images[i]=refined
        key = tuple(d[k] for k in ['length','phase','base_variance','scheme','width'])
        transposes.setdefault(key,{})[d['orientation']]=dn
        if time.monotonic()-began>protocol['phase_wall_seconds']:
            raise ValueError('audit phase wall cap')
    for views in transposes.values():
        a,b=views['V'],views['H']
        if a != [b[x*size+y] for y in range(size) for x in range(size)]:
            raise ValueError('transpose control')
    pairs=[]
    for group,indices in groups.items():
        for a,b in combinations(indices,2):
            bounds,witness=distance(images[a][0],images[b][0],80); finer,_=distance(fine_images[a],fine_images[b],112)
            if not bounds[0]<=finer[0]<=finer[1]<=bounds[1] or bounds[1]-bounds[0]>4:
                raise ValueError('pair separation refinement/width')
            decisions=[]
            for epsilon in protocol['error_budgets_DN']:
                threshold=2*Q(epsilon)*(1<<40)
                status='DISJOINT' if bounds[0]>threshold else 'OVERLAP' if bounds[1]<=threshold else 'UNRESOLVED'
                decisions.append({'epsilon_DN':epsilon,'status':status})
            known=not rows[a]['unresolved_quantized_pixels'] and not rows[b]['unresolved_quantized_pixels']
            pairs.append({'group':group,'indices':[a,b],'distance_bounds_units_2neg40_DN':bounds,'lower_witness_pixel_index':witness,
                'ideal_separation_certified':bounds[0]>0,'quantized_equal':images[a][1]==images[b][1] if known else None,'bounded_error':decisions})
    summary={'cases':len(rows),'triples':len(groups),'pair_comparisons':len(pairs),'ideal_separations_certified':sum(p['ideal_separation_certified'] for p in pairs),
        'quantized_equal_pairs':sum(p['quantized_equal'] is True for p in pairs),'quantized_distinct_pairs':sum(p['quantized_equal'] is False for p in pairs),
        'unresolved_quantized_pixels':sum(r['unresolved_quantized_pixels'] for r in rows),
        'bounded_error_counts':{e:{s:sum(c['status']==s for p in pairs for c in p['bounded_error'] if c['epsilon_DN']==e) for s in ['DISJOINT','OVERLAP','UNRESOLVED']} for e in protocol['error_budgets_DN']},'new_measurements':0}
    expected={'version':record.VERSION,'freeze_sha256':pin,'source_inputs_sha256':record.sha(record.OWNER/protocol['parent_inputs']),
              'rows':rows,'pairs':pairs,'summary':summary,'limits':protocol['limits']}
    if report != expected:
        raise ValueError('complete Gaussian report mismatch')
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'study_sha256':study_pin,'summary':summary,
        'axis_weight_refinements':axis_checks,'ideal_pixel_refinements':pixel_checks,'transpose_pairs':len(transposes),
        'primary_modules_imported':False,'shared_Gaussian_theory_and_rational_arithmetic':True,'formal_proof_checker':False,'physical_validation':False}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args()
    path=record.STAGE/'results/audit.json';study=record.STAGE/'results/study.json'
    if record.sha(study)!=a.study_sha256:raise ValueError('external study pin')
    if a.action=='replay' and (not a.audit_sha256 or record.sha(path)!=a.audit_sha256):raise ValueError('external audit pin')
    result=verify(record.load(study),a.freeze_sha256,a.study_sha256)
    if a.action=='capture':record.write(path,result)
    elif path.read_bytes()!=record.encoded(result):raise ValueError('exact independent audit replay')
    print({'status':'PASS','audit_sha256':record.sha(path),'summary':result['summary']})
