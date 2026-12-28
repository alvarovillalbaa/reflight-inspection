"""Exact separable intensity moments and finite collision certificates."""
from fractions import Fraction as Q
from math import ceil

def outward(lo,hi,bits=128):
    scale=1<<bits
    return [str(Q((lo*scale).__floor__(),scale)),str(Q((hi*scale).__ceil__(),scale))]

def moments(row,bits=128):
    A=1<<row['axis_bits'];c=Q(row['definition']['contrast'])
    x,y=row['axes']['x'],row['axes']['y']
    if not x or not y or c.denominator!=1 or not 0<=c<=240:raise ValueError('source contrast/axes')
    if any(len(v)!=2 or any(type(n)!=int for n in v) or not 0<=v[0]<=v[1]<=A for v in x+y):raise ValueError('source interval domain')
    min_gray=Q(240*A*A-c*max(v[1] for v in x)*max(v[1] for v in y),255*A*A)
    if min_gray<=0:raise ValueError('source positive intensity required')
    endpoints=[];P=len(x)*len(y);B=240*A*A;D=255*A*A
    for side in [1,0]:
        xx=[v[side] for v in x];yy=[v[side] for v in y]
        s=sum(xx)*sum(yy);s2=sum(v*v for v in xx)*sum(v*v for v in yy)
        endpoints.append((Q(P*B-c*s,D),Q(P*B*B-2*B*c*s+c*c*s2,D*D)))
    return {'pixel_count':P,'strict_positive_intensity_lower':str(min_gray),'sum_u':outward(endpoints[0][0],endpoints[1][0],bits),'sum_u_squared':outward(endpoints[0][1],endpoints[1][1],bits)}

def collision(E,N,second_moment_sum):
    if type(N)!=int or N<=0 or Q(E)<0 or Q(second_moment_sum)<0:raise ValueError('exposure/gate/moment domain')
    return Q(E)**2*Q(second_moment_sum)/(4*N)

def validate(risk,target):
    lo,hi=map(Q,risk);alpha=Q(target)
    if not 0<=lo<=hi<=Q(1,2) or not 0<alpha<Q(1,2):raise ValueError('risk/target domain')
    return lo,hi,alpha

def sufficient(risk,K,target):
    lo,hi,alpha=validate(risk,target);K=Q(K)
    if K<0:raise ValueError('collision coefficient')
    if hi>alpha:return {'status':'RAW_UPPER_ABOVE_TARGET','gate_count':None,'bound_at_count':None,'bound_at_previous':None}
    if hi==alpha and K>0:return {'status':'NO_STRICT_RAW_MARGIN','gate_count':None,'bound_at_count':None,'bound_at_previous':None}
    n=max(1,ceil(K/(alpha-hi))) if hi<alpha else 1
    return {'status':'FINITE_SUFFICIENT_BOUND','gate_count':n,'bound_at_count':str(min(Q(1,2),hi+K/n)),'bound_at_previous':str(min(Q(1,2),hi+K/(n-1))) if n>1 else None}

def decision(risk,K,target,N,necessary):
    lo,hi,alpha=validate(risk,target)
    if type(N)!=int or N<=0 or Q(K)<0:raise ValueError('gate/collision domain')
    reasons=[]
    if lo>alpha:reasons.append('RAW_INFORMATION_AT_FIXED_EXPOSURE')
    if necessary['status']=='CERTIFICATE_THRESHOLD' and N<necessary['first_not_excluded']:reasons.append('BINARY_GATE_COUNT_AT_ANY_EXPOSURE')
    elif necessary['status']=='INFINITE_NECESSARY_GATES':reasons.append('BINARY_GATE_COUNT_AT_ANY_EXPOSURE')
    upper=min(Q(1,2),hi+Q(K)/N)
    if reasons and upper<=alpha:raise ValueError('inconsistent source certificates')
    return {'status':'TARGET_IMPOSSIBLE' if reasons else 'UNIFORM_SPLIT_CLASSIFIER_EXISTS' if upper<=alpha else 'UNRESOLVED','exclusion_reasons':reasons,'upper_risk_bound':str(upper)}
