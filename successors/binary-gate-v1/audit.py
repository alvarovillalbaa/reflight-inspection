"""Separate constant/ceiling/power verification; no primary arithmetic imports."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction as F
import time
import record


def require(ok,message):
    if not ok:
        raise ValueError(message)


def exponential(x):
    x=F(x)
    require(0<=x<=2,'audit exp domain')
    terms=[F(1)]
    for n in range(1,129):
        terms.append(terms[-1]*x/n)
    first=terms[-1]*x/129
    return sum(terms),sum(terms)+first/(1-x/130)


def check_constant(c):
    a,b=map(F,c['root_bounds'])
    require(1<a<b<2 and b-a==F(1,1<<80),'constant root bracket width')
    require((2-a)*exponential(a)[0]>2 and (2-b)*exponential(b)[1]<2,'root endpoint signs')
    bounds=[b*(2-b),a*(2-a)]
    require(c['sharp_scalar_constant_bounds']==list(map(str,bounds)),'sharp constant substitution')
    return bounds


def reconstruct(row):
    require(row['axis_bits']==80 and set(row['axes'])=={'x','y'},'source schema')
    den=255*(1<<160)
    c=int(row['definition']['contrast'])
    return [(240*(1<<160)-c*x[1]*y[1],240*(1<<160)-c*x[0]*y[0],den)
            for y in row['axes']['y'] for x in row['axes']['x']]


def contribution_sum(first,second,c):
    total=0
    for (al,ah,d),(bl,bh,e) in zip(first,second,strict=True):
        if not 0<al<=ah or not 0<bl<=bh:
            return None
        delta=max(abs(ah*e-bl*d),abs(bh*d-al*e))
        m=min(al*e,bl*d)
        num=c.numerator*delta*delta*(1<<128)
        den=c.denominator*8*m*m
        quotient,remainder=divmod(num,den)
        total+=quotient+bool(remainder)
    return F(total,1<<128)


def powered(base,exponent):
    scale=1<<320
    def recurse(n):
        if not n:
            return scale,scale
        lo,hi=recurse(n//2)
        lo=lo*lo//scale
        hi=-(-hi*hi//scale)
        if n%2:
            lo=lo*base.numerator//base.denominator
            hi=-(-hi*base.numerator//base.denominator)
        return lo,hi
    lo,hi=recurse(exponent)
    return F(lo,scale),min(F(1),F(hi,scale))


def lower_risk(q):
    x=1-q
    scale=1<<256
    with localcontext() as c:
        c.prec=130
        n=int((Decimal(x.numerator)/Decimal(x.denominator)).sqrt()*scale)
    target=x.numerator*scale*scale
    while n*n*x.denominator>target:
        n-=1
    while (n+1)**2*x.denominator<=target:
        n+=1
    upper=F(n if n*n*x.denominator==target else n+1,scale)
    return q/(2*(1+upper))


def verify(report,pin,study_pin):
    began=time.monotonic()
    p=record.checked(pin)
    parent=record.load(record.OWNER/p['parent_report'])
    require(report['version']==record.VERSION and report['freeze_sha256']==pin,'version/freeze')
    for key in ['channel','binary_task','limits']:
        require(report[key]==p[key],key+' mismatch')
    require(report['parent_report_sha256']==record.sha(record.OWNER/p['parent_report']),'Gaussian source pin')
    require(report['parent_photon_report_sha256']==record.sha(record.OWNER/p['parent_photon_report']),'raw photon source pin')
    require(len(report['pairs'])==len(parent['pairs'])==576 and len(report['roles'])==2880,'complete denominators')
    c=check_constant(report['constant_certificate'])[1]
    images=[reconstruct(r) for r in parent['rows']]
    require(len(images)==576 and all(len(v)==1024 for v in images),'source image denominator')
    counts={str(k):{t:{} for t in p['binary_equal_prior_error_targets']} for k in p['gate_budgets']}
    supported=equal=cards_checked=decisions=0
    for index,(old,row) in enumerate(zip(parent['pairs'],report['pairs'],strict=True)):
        require(row['pair_index']==index and row['indices']==old['indices'] and row['group']==old['group'] and row['parent_DN_equal']==old['quantized_equal'],'pair identity')
        a,b=old['indices'];theta=contribution_sum(images[a],images[b],c)
        base=max(F(0),1-theta) if theta is not None else None
        require(row['theta_upper']==(str(theta) if theta is not None else None),'theta exact ceiling sum')
        require(row['one_gate_affinity_lower']==(str(base) if base is not None else None),'base certificate')
        require(row['status']==('SUPPORTED' if base is not None else 'UNSUPPORTED_NONPOSITIVE_INTENSITY'),'source support')
        supported+=base is not None;equal+=old['quantized_equal']
        require(len(row['necessary_gate_cards'])==(3 if base is not None else 0),'threshold denominator')
        for target,card in zip(p['binary_equal_prior_error_targets'],row['necessary_gate_cards']):
            require(card['alpha']==target,'threshold target identity')
            cut=4*F(target)*(1-F(target));low=card['last_excluded'];high=card['first_not_excluded']
            if base==1:
                require(card=={'alpha':target,'status':'INFINITE_NECESSARY_GATES','last_excluded':None,'first_not_excluded':None},'identical channel threshold')
            elif card['status']=='CERTIFICATE_THRESHOLD':
                require(type(low) is int and type(high) is int and low+1==high and 0<=low<high<=p['primary']['maximum_gate_search'],'adjacent threshold integers')
                require(powered(base,2*high)[1]<=cut,'threshold nonexclusion side')
                require(low==0 or powered(base,2*low)[0]>cut,'threshold exclusion side')
            elif card['status']=='SEARCH_CAP':
                require(low==p['primary']['maximum_gate_search'] and high is None and powered(base,2*low)[0]>cut,'search cap witness')
            elif card['status']=='UNRESOLVED_ARITHMETIC':
                require(type(low) is int and type(high) is int and 0<=low<high,'unresolved bracket')
                require(low==0 or powered(base,2*low)[0]>cut,'unresolved lower witness')
            else:
                raise ValueError('unknown threshold status')
            cards_checked+=1
        for j,k in enumerate(p['gate_budgets']):
            r=report['roles'][index*5+j]
            require(r['pair_index']==index and r['independent_gates']==k and len(r['targets'])==3,'gate role identity')
            fine=powered(base,2*k) if base is not None else None
            for target,query in zip(p['binary_equal_prior_error_targets'],r['targets'],strict=True):
                require(query['alpha']==target,'risk target identity')
                status=query['status']
                if base is None:
                    require(status=='UNSUPPORTED_NONPOSITIVE_INTENSITY' and query['square_affinity_certificate'] is None and query['risk_lower'] is None and query['power_bits'] is None,'unsupported role')
                else:
                    lo,hi=map(F,query['square_affinity_certificate'])
                    bits=query['power_bits']
                    require(bits in [128,192,256] and 0<=lo<=fine[0]<=fine[1]<=hi<=1,'power enclosure')
                    require((hi-lo)<=F(4*k,1<<bits),'power width budget')
                    cut=4*F(target)*(1-F(target))
                    expected='TARGET_IMPOSSIBLE_ALL_EXPOSURES' if lo>cut else 'BOUND_NOT_EXCLUDING' if hi<=cut else 'UNRESOLVED_ARITHMETIC'
                    require(status==expected,'target status')
                    rl=F(query['risk_lower']);exact_lower=lower_risk(lo)
                    require(0<=rl<=exact_lower and exact_lower-rl<F(2,1<<80),'risk display certificate')
                counts[str(k)][target][status]=counts[str(k)][target].get(status,0)+1
                decisions+=1
        if time.monotonic()-began>p['phase_wall_seconds']:
            raise ValueError('audit phase cap')
    summary={'images':576,'pairs':576,'gate_roles':2880,'target_roles':decisions,'threshold_cards':cards_checked,
             'supported_pairs':supported,'parent_DN_equal_pairs':equal,'by_gates':counts,'new_measurements':0}
    require(report['summary']==summary,'summary reconstruction')
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'study_sha256':study_pin,
            'summary':summary,'pixels_reconstructed':589824,'pair_pixel_comparisons':589824,
            'threshold_boundaries_checked':cards_checked,'target_roles_checked':decisions,
            'primary_modules_imported':False,'source_Gaussian_arithmetic_reused':True,
            'formal_proof_checker':False,'limits':p['limits']}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256',required=True);parser.add_argument('--audit-sha256');args=parser.parse_args()
    source=record.STAGE/'results/study.json';path=record.STAGE/'results/audit.json'
    require(record.sha(source)==args.study_sha256,'external study pin')
    result=verify(record.load(source),args.freeze_sha256,args.study_sha256)
    if args.action=='capture':record.write(path,result)
    else:require(record.sha(path)==args.audit_sha256 and path.read_bytes()==record.encoded(result),'strict audit replay')
    print({'status':'PASS','audit_sha256':record.sha(path),'summary':result['summary']})
