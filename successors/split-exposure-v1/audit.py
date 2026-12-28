"""Independent pixel enumeration and direct fixed-resource report verification."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import time
import record

def require(ok,message):
    if not ok:raise ValueError(message)

def pixel_moments(row,bits=128):
    A=2**row['axis_bits'];contrast=Q(row['definition']['contrast']);den=255*A*A
    require(contrast.denominator==1 and 0<=contrast<=240,'audit contrast')
    x,y=row['axes']['x'],row['axes']['y'];require(bool(x) and bool(y),'audit axes')
    totals=[0,0];squares=[0,0];minimum=None
    for yy in y:
        for xx in x:
            require(all(len(v)==2 and all(type(n)==int for n in v) and 0<=v[0]<=v[1]<=A for v in [xx,yy]),'audit axis interval')
            low=240*A*A-int(contrast)*xx[1]*yy[1];high=240*A*A-int(contrast)*xx[0]*yy[0]
            require(0<low<=high<=den,'audit positive gray')
            minimum=low if minimum is None else min(minimum,low)
            totals[0]+=low;totals[1]+=high;squares[0]+=low*low;squares[1]+=high*high
    scale=2**bits
    def box(ns,d):
        out=[]
        for side,n in enumerate(ns):
            q,rem=divmod(n*scale,d);out.append(str(Q(q+(1 if side and rem else 0),scale)))
        return out
    return {'pixel_count':len(x)*len(y),'strict_positive_intensity_lower':str(Q(minimum,den)),'sum_u':box(totals,den),'sum_u_squared':box(squares,den*den)}

def direct_threshold(risk,K,target):
    low,high=map(Q,risk);alpha=Q(target);K=Q(K)
    require(0<=low<=high<=Q(1,2) and 0<alpha<Q(1,2) and K>=0,'audit risk/target')
    status='RAW_UPPER_ABOVE_TARGET' if high>alpha else 'NO_STRICT_RAW_MARGIN' if high==alpha and K>0 else 'FINITE_SUFFICIENT_BOUND'
    n=None
    if status=='FINITE_SUFFICIENT_BOUND':
        if high<alpha:
            ratio=K/(alpha-high);q,rem=divmod(ratio.numerator,ratio.denominator);n=max(1,q+int(bool(rem)))
        else:n=1
        require(high+K/n<=alpha,'threshold sufficient')
        if n>1:require(high+K/(n-1)>alpha,'previous threshold bound must fail')
    return {'status':status,'gate_count':n,'bound_at_count':str(min(Q(1,2),high+K/n)) if n else None,'bound_at_previous':str(min(Q(1,2),high+K/(n-1))) if n and n>1 else None}

def verify(d,tape,pin,study_pin):
    began=time.monotonic();p=record.checked(pin);s=record.sources(p);g,r,b=s['gaussian'],s['raw'],s['binary']
    require(len(g['rows'])==p['images'] and len(g['pairs'])==len(r['pairs'])==len(b['pairs'])==p['pairs'],'complete source cohort')
    require(len(d['images'])==p['images'] and len(d['pairs'])==p['pairs'] and len(d['exposures'])==p['pairs']*len(p['reference_exposures']),'complete output cohort')
    images=[]
    for i,(row,card) in enumerate(zip(g['rows'],d['images'],strict=True)):
        expected={'image_index':i,'source_row_sha256':record.digest(row),**pixel_moments(row,p['moment_bits'])}
        require(row['index']==i and expected['pixel_count']==p['pixels_per_image'] and card==expected,'independent image moment:'+str(i));images.append(expected)
    raw_counts=Counter();threshold_counts=Counter();decision_counts=Counter();reasons=Counter();by_grid={};cursor=0
    for i,(parent,pair) in enumerate(zip(g['pairs'],d['pairs'],strict=True)):
        rp,bp=r['pairs'][i],b['pairs'][i];ids=parent['indices']
        require(ids==rp['indices']==bp['indices'] and rp['pair_index']==bp['pair_index']==i and parent['group']==rp['group']==bp['group'] and parent['quantized_equal']==rp['parent_DN_equal']==bp['parent_DN_equal'],'accepted pair identity')
        require(pair=={'pair_index':i,'indices':ids,'group':parent['group'],'parent_DN_equal':parent['quantized_equal'],'accepted_raw_distance_bounds':rp['distance_bounds'],'accepted_necessary_gate_cards':bp['necessary_gate_cards']},'output pair identity')
        require(Q(rp['distance_bounds'][0])>0,'distinct source vectors')
        need={c['alpha']:c for c in bp['necessary_gate_cards']};require(len(need)==len(p['targets']) and set(need)==set(p['targets']),'necessary target coverage')
        for offset,E in enumerate(p['reference_exposures']):
            j=i*len(p['reference_exposures'])+offset;raw=r['roles'][j];role=d['exposures'][j]
            require(raw['pair_index']==i and raw['full_white_expected_photons_per_pixel']==E,'raw role identity')
            low,high=map(Q,raw['binary_equal_prior_risk_bounds']);require(0<=low<=high<=Q(1,2),'raw enclosure')
            k=[Q(E*E,4)*sum(Q(images[k]['sum_u_squared'][side]) for k in ids) for side in [0,1]]
            targets=[]
            for alpha,accepted in zip(p['targets'],raw['targets'],strict=True):
                a=Q(alpha);rs='TARGET_IMPOSSIBLE' if low>a else 'IDEAL_COUNT_CLASSIFIER_EXISTS' if high<=a else 'UNRESOLVED'
                require(accepted=={'alpha':alpha,'status':rs},'accepted raw target')
                threshold=direct_threshold(raw['binary_equal_prior_risk_bounds'],k[1],alpha)
                card={'alpha':alpha,'accepted_raw_status':rs,'accepted_necessary_gate_card':need[alpha],'sufficient':threshold};targets.append(card);raw_counts[rs]+=1;threshold_counts[threshold['status']]+=1
                if threshold['gate_count'] and need[alpha]['status']=='CERTIFICATE_THRESHOLD':require(threshold['gate_count']>=need[alpha]['first_not_excluded'],'necessary/sufficient consistency')
            expected={'exposure_role':j,'pair_index':i,'reference_exposure':E,'accepted_raw_risk_bounds':raw['binary_equal_prior_risk_bounds'],'collision_coefficient_bounds':list(map(str,k)),'expected_detected_crop_photons_under_hypotheses':[[str(Q(E)*Q(v)) for v in images[n]['sum_u']] for n in ids],'targets':targets}
            require(role==expected,'exposure/threshold reconstruction:'+str(j))
            for N in p['gate_counts']:
                for alpha in p['targets']:
                    a=Q(alpha);why=[]
                    if low>a:why.append('RAW_INFORMATION_AT_FIXED_EXPOSURE')
                    card=need[alpha]
                    if card['status']=='CERTIFICATE_THRESHOLD':
                        require(type(card['first_not_excluded'])==int and card['first_not_excluded']==card['last_excluded']+1,'accepted adjacent necessity')
                        if N<=card['last_excluded']:why.append('BINARY_GATE_COUNT_AT_ANY_EXPOSURE')
                    elif card['status']=='INFINITE_NECESSARY_GATES':why.append('BINARY_GATE_COUNT_AT_ANY_EXPOSURE')
                    upper=min(Q(1,2),high+k[1]/N);sufficient=(high*N+k[1]<=a*N)
                    require(not (why and sufficient),'conflicting certificates')
                    status='TARGET_IMPOSSIBLE' if why else 'UNIFORM_SPLIT_CLASSIFIER_EXISTS' if sufficient else 'UNRESOLVED'
                    expected_row={'row_id':cursor,'exposure_role':j,'gate_count':N,'alpha':alpha,'status':status,'exclusion_reasons':why,'upper_risk_bound':str(upper)}
                    require(cursor<len(tape) and tape[cursor]==expected_row,'decision reconstruction:'+str(cursor));cursor+=1;decision_counts[status]+=1;reasons.update(why)
                    by_grid.setdefault(f'{E}|{N}|{alpha}',Counter())[status]+=1
        require(time.monotonic()-began<=p['phase_wall_seconds'],'audit phase cap')
    require(cursor==len(tape)==p['pairs']*len(p['reference_exposures'])*len(p['gate_counts'])*len(p['targets']),'complete decision tape')
    counts={'images':len(images),'pixels':len(images)*p['pixels_per_image'],'pairs':len(d['pairs']),'exposure_roles':len(d['exposures']),'threshold_cards':len(d['exposures'])*len(p['targets']),'finite_gate_decisions':len(tape),'parent_DN_equal_pairs':sum(c['parent_DN_equal'] for c in d['pairs']),'accepted_raw_target_statuses':dict(sorted(raw_counts.items())),'sufficient_threshold_statuses':dict(sorted(threshold_counts.items())),'decision_statuses':dict(sorted(decision_counts.items())),'exclusion_reason_counts':dict(sorted(reasons.items())),'by_exposure_gate_target':{k:dict(sorted(v.items())) for k,v in sorted(by_grid.items())}}
    expected={'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'sources':p['sources'],'channel':p['channel'],'binary_task':p['binary_task'],'units':p['units'],'images':d['images'],'pairs':d['pairs'],'exposures':d['exposures'],'decision_tape_sha256':hashlib.sha256(record.tape_bytes(tape)).hexdigest(),'counts':counts,'fixed_exposure_risk_convergence_proved':True,'uniform_schedule_minimizes_this_collision_bound':True,'monotone_risk_under_integer_refinements_only':True,'positive_distinct_intensity_limits_do_not_commute':True,'new_measurements':0,'physical_validation':False,'limits':p['limits']}
    require(d==expected,'complete report metadata/count/theory/limit')
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'study_sha256':study_pin,'decision_tape_sha256':d['decision_tape_sha256'],'counts':counts,'independently_enumerated_pixels':counts['pixels'],'independently_rebuilt_threshold_cards':counts['threshold_cards'],'independently_rebuilt_decisions':cursor,'primary_imported':False,'old_Gaussian_raw_risk_and_gate_proofs_recomputed':False,'shared_source_axes_theory_and_stdlib':True,'formal_proof_checker':False,'physical_validation':False,'new_measurements':0}

if __name__=='__main__':
    c=argparse.ArgumentParser();c.add_argument('action',choices=['capture','replay']);c.add_argument('--freeze-sha256',required=True);c.add_argument('--study-sha256',required=True);c.add_argument('--audit-sha256');a=c.parse_args();path=record.STAGE/'results/audit.json';sp=record.STAGE/'results/study.json'
    require(record.sha(sp)==a.study_sha256,'external study pin');d=verify(record.load(sp),record.read_tape(record.STAGE/'results/decisions.json.gz'),a.freeze_sha256,a.study_sha256)
    if a.action=='capture':record.write(path,d)
    else:require(record.sha(path)==a.audit_sha256 and path.read_bytes()==record.encoded(d),'strict audit replay')
    print({'status':'PASS','audit_sha256':record.sha(path),'pixels':d['independently_enumerated_pixels'],'thresholds':d['independently_rebuilt_threshold_cards'],'decisions':d['independently_rebuilt_decisions']})
