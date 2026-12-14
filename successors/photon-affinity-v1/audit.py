"""Separate photon distance/exp arithmetic;no primary kernel or study imports."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction as F
from functools import lru_cache
import time
import record


def dyadic(lo,hi,bits):
    s=1<<bits
    return F((lo*s).__floor__(),s),F((hi*s).__ceil__(),s)


@lru_cache(None)
def sqrt_bounds(x):
    x=F(x)
    if x<0:raise ValueError('audit square-root domain')
    s=1<<128
    with localcontext() as c:
        c.prec=100
        n=int((Decimal(x.numerator)/Decimal(x.denominator)).sqrt()*s)
    value=x.numerator*s*s
    while n*n*x.denominator>value:n-=1
    while (n+1)**2*x.denominator<=value:n+=1
    if not n*n*x.denominator<=value<(n+1)**2*x.denominator:raise ValueError('root certificate')
    return F(n,s),F(n if n*n*x.denominator==value else n+1,s)


def reconstruct(row):
    if row['axis_bits']!=80 or set(row['axes'])!={'x','y'}:raise ValueError('source axis schema')
    unit=1<<80
    values=[]
    c=F(row['definition']['contrast'])
    for y in row['axes']['y']:
        for x in row['axes']['x']:
            low=(240-c*F(x[1],unit)*F(y[1],unit))/255
            high=(240-c*F(x[0],unit)*F(y[0],unit))/255
            if not 0<low<=high<1:raise ValueError('positive normalized intensity')
            values.append((low,high))
    if len(values)!=1024:raise ValueError('source image denominator')
    return values


def squared_root_difference(x,y):
    a,b=sqrt_bounds(x),sqrt_bounds(y)
    delta=(x-y)**2
    return delta/(a[1]+b[1])**2,delta/(a[0]+b[0])**2


def distance(a,b):
    low=high=F(0)
    for x,y in zip(a,b,strict=True):
        if x[0]>y[1]:near=squared_root_difference(x[0],y[1])[0]
        elif y[0]>x[1]:near=squared_root_difference(y[0],x[1])[0]
        else:near=F(0)
        far=max(squared_root_difference(x[1],y[0])[1],squared_root_difference(y[1],x[0])[1])
        lo,hi=dyadic(near,far,160)
        low+=lo;high+=hi
    return low,high


@lru_cache(None)
def exp_bound(x):
    x=F(x)
    if x<0:raise ValueError('audit exponent domain')
    if not x:return F(1),F(1)
    if x>=160:return F(0),F(1,1<<160)
    y=x;squarings=0
    while y>F(1,4):y/=2;squarings+=1
    total=term=F(1)
    for k in range(1,81):
        term*=y/k;total+=term
    next_term=term*y/81
    tail=next_term/(1-y/82)
    lo,hi=dyadic(1/(total+tail),1/total,192)
    for _ in range(squarings):lo,hi=dyadic(lo*lo,hi*hi,192)
    return max(F(0),lo),min(F(1),hi)


def risk(d,n):
    low=exp_bound(n*d[1]/2)[0];high=exp_bound(n*d[0]/2)[1]
    lower=(1-sqrt_bounds(1-low*low)[1])/2
    return (low,high),dyadic(max(F(0),lower),high/2,112)


def require(ok,message):
    if not ok:raise ValueError(message)


def contained(inner,outer):
    a,b=map(F,inner);c,d=map(F,outer)
    return c<=a<=b<=d


def verify(report,pin,study_pin):
    began=time.monotonic();p=record.checked(pin)
    parent=record.load(record.OWNER/p['parent_report'])
    require(report['version']==record.VERSION and report['freeze_sha256']==pin,'version/freeze')
    require(report['parent_report_sha256']==record.sha(record.OWNER/p['parent_report']),'parent report pin')
    for key in ['channel','binary_task','limits']:require(report[key]==p[key],key+' changed')
    require(len(report['pairs'])==len(parent['pairs'])==576 and len(report['roles'])==2304,'complete denominators')
    images=[reconstruct(r) for r in parent['rows']]
    require(len(images)==576,'source image denominator')
    counts={str(n):{t:{s:0 for s in ['TARGET_IMPOSSIBLE','IDEAL_COUNT_CLASSIFIER_EXISTS','UNRESOLVED']} for t in p['binary_equal_prior_error_targets']} for n in p['full_white_expected_photons_per_pixel']}
    distance_rows=[];positive=equal=0;decisions=0
    for k,(old,row) in enumerate(zip(parent['pairs'],report['pairs'],strict=True)):
        require(row['pair_index']==k and row['indices']==old['indices'] and row['group']==old['group'] and row['parent_DN_equal']==old['quantized_equal'],'pair identity')
        a,b=old['indices'];d=distance(images[a],images[b])
        require(contained(d,row['distance_bounds']),'distance enclosure')
        positive+=F(row['distance_bounds'][0])>0;equal+=row['parent_DN_equal']
        distance_rows.append({'pair_index':k,'distance_bounds':[str(v) for v in d]})
        for j,n in enumerate(p['full_white_expected_photons_per_pixel']):
            r=report['roles'][4*k+j]
            require(r['pair_index']==k and r['full_white_expected_photons_per_pixel']==n,'exposure role identity')
            affinity,br=risk(d,n)
            require(contained(affinity,r['affinity_bounds']),'affinity enclosure')
            require(contained(br,r['binary_equal_prior_risk_bounds']),'risk enclosure')
            pl,ph=map(F,r['binary_equal_prior_risk_bounds'])
            require(0<=pl<=ph<=F(1,2),'risk domain')
            require(len(r['targets'])==3,'target denominator')
            for t,c in zip(p['binary_equal_prior_error_targets'],r['targets'],strict=True):
                status='TARGET_IMPOSSIBLE' if pl>F(t) else 'IDEAL_COUNT_CLASSIFIER_EXISTS' if ph<=F(t) else 'UNRESOLVED'
                require(c=={'alpha':t,'status':status},'target comparison')
                require(status!='TARGET_IMPOSSIBLE' or br[0]>F(t),'impossibility witness')
                require(status!='IDEAL_COUNT_CLASSIFIER_EXISTS' or br[1]<=F(t),'existence witness')
                counts[str(n)][t][status]+=1;decisions+=1
        if time.monotonic()-began>p['phase_wall_seconds']:raise ValueError('audit wall cap')
    summary={'images':576,'pairs':576,'exposure_roles':2304,'target_roles':decisions,'parent_DN_equal_pairs':equal,
             'positive_distance_lower_bounds':positive,'by_exposure':counts,'new_measurements':0}
    require(report['summary']==summary,'summary reconstruction')
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'study_sha256':study_pin,'summary':summary,
            'distance_refinements':distance_rows,'pixels_reconstructed':576*1024,'pair_pixel_comparisons':576*1024,
            'affinity_and_risk_roles':2304,'target_decisions':decisions,'primary_modules_imported':False,
            'parent_Gaussian_arithmetic_reused_not_recomputed':True,'formal_proof_checker':False,'limits':p['limits']}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256',required=True);parser.add_argument('--audit-sha256');args=parser.parse_args()
    source=record.STAGE/'results/study.json';path=record.STAGE/'results/audit.json'
    require(record.sha(source)==args.study_sha256,'external primary pin')
    result=verify(record.load(source),args.freeze_sha256,args.study_sha256)
    if args.action=='capture':record.write(path,result)
    else:require(record.sha(path)==args.audit_sha256 and path.read_bytes()==record.encoded(result),'strict audit replay')
    print({'status':'PASS','freeze_sha256':args.freeze_sha256,'study_sha256':args.study_sha256,'audit_sha256':record.sha(path),'target_decisions':result['target_decisions']})
