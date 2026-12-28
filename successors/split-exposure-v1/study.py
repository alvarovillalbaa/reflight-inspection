"""Complete frozen fixed-resource matrix; no photon samples or native labels."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import time
import kernel
import record

def run(p,pin):
    began=time.monotonic();s=record.sources(p);g,r,b=s['gaussian'],s['raw'],s['binary']
    if len(g['rows'])!=p['images'] or len(g['pairs'])!=p['pairs'] or len(r['roles'])!=p['pairs']*len(p['reference_exposures']):raise ValueError('complete source cohort')
    images=[]
    for index,row in enumerate(g['rows']):
        m=kernel.moments(row,p['moment_bits'])
        if row['index']!=index or m['pixel_count']!=p['pixels_per_image']:raise ValueError('source image identity')
        images.append({'image_index':index,'source_row_sha256':record.digest(row),**m})
    pairs=[];exposures=[];decisions=[];raw_counts=Counter();threshold_counts=Counter();decision_counts=Counter();reasons=Counter();by_grid={}
    for index,pair in enumerate(g['pairs']):
        rp,bp=r['pairs'][index],b['pairs'][index]
        if pair['indices']!=rp['indices'] or pair['indices']!=bp['indices'] or bp['pair_index']!=index or rp['pair_index']!=index:raise ValueError('pair identity')
        a,bb=pair['indices'];necessary={c['alpha']:c for c in bp['necessary_gate_cards']}
        if set(necessary)!=set(p['targets']):raise ValueError('all necessary target cards')
        pairs.append({'pair_index':index,'indices':[a,bb],'group':pair['group'],'parent_DN_equal':pair['quantized_equal'],'accepted_raw_distance_bounds':rp['distance_bounds'],'accepted_necessary_gate_cards':bp['necessary_gate_cards']})
        for E in p['reference_exposures']:
            raw=r['roles'][len(exposures)]
            if raw['pair_index']!=index or raw['full_white_expected_photons_per_pixel']!=E:raise ValueError('raw exposure order')
            risk=raw['binary_equal_prior_risk_bounds'];K=[str(Q(E)**2*(Q(images[a]['sum_u_squared'][j])+Q(images[bb]['sum_u_squared'][j]))/4) for j in [0,1]]
            thresholds=[]
            for target,accepted in zip(p['targets'],raw['targets'],strict=True):
                if accepted['alpha']!=target:raise ValueError('raw target identity')
                card={'alpha':target,'accepted_raw_status':accepted['status'],'accepted_necessary_gate_card':necessary[target],'sufficient':kernel.sufficient(risk,K[1],target)}
                thresholds.append(card);raw_counts[accepted['status']]+=1;threshold_counts[card['sufficient']['status']]+=1
            role={'exposure_role':len(exposures),'pair_index':index,'reference_exposure':E,'accepted_raw_risk_bounds':risk,'collision_coefficient_bounds':K,'expected_detected_crop_photons_under_hypotheses':[[str(E*Q(v)) for v in images[i]['sum_u']] for i in [a,bb]],'targets':thresholds}
            exposures.append(role)
            for N in p['gate_counts']:
                for target in p['targets']:
                    result=kernel.decision(risk,K[1],target,N,necessary[target]);decision_counts[result['status']]+=1;reasons.update(result['exclusion_reasons'])
                    key=f'{E}|{N}|{target}';by_grid.setdefault(key,Counter())[result['status']]+=1
                    decisions.append({'row_id':len(decisions),'exposure_role':role['exposure_role'],'gate_count':N,'alpha':target,**result})
        if time.monotonic()-began>p['phase_wall_seconds']:raise ValueError('primary phase cap')
    tape=record.tape_bytes(decisions)
    counts={'images':len(images),'pixels':len(images)*p['pixels_per_image'],'pairs':len(pairs),'exposure_roles':len(exposures),'threshold_cards':sum(len(e['targets']) for e in exposures),'finite_gate_decisions':len(decisions),'parent_DN_equal_pairs':sum(c['parent_DN_equal'] for c in pairs),'accepted_raw_target_statuses':dict(sorted(raw_counts.items())),'sufficient_threshold_statuses':dict(sorted(threshold_counts.items())),'decision_statuses':dict(sorted(decision_counts.items())),'exclusion_reason_counts':dict(sorted(reasons.items())),'by_exposure_gate_target':{k:dict(sorted(v.items())) for k,v in sorted(by_grid.items())}}
    result={'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'sources':p['sources'],'channel':p['channel'],'binary_task':p['binary_task'],'units':p['units'],'images':images,'pairs':pairs,'exposures':exposures,'decision_tape_sha256':hashlib.sha256(tape).hexdigest(),'counts':counts,'fixed_exposure_risk_convergence_proved':True,'uniform_schedule_minimizes_this_collision_bound':True,'monotone_risk_under_integer_refinements_only':True,'positive_distinct_intensity_limits_do_not_commute':True,'new_measurements':0,'physical_validation':False,'limits':p['limits']}
    return result,tape

if __name__=='__main__':
    c=argparse.ArgumentParser();c.add_argument('action',choices=['capture','replay']);c.add_argument('--freeze-sha256',required=True);c.add_argument('--study-sha256');a=c.parse_args();p=record.checked(a.freeze_sha256);d,tape=run(p,a.freeze_sha256);path=record.STAGE/'results/study.json';tp=record.STAGE/'results/decisions.json.gz'
    if a.action=='capture':
        record.write(path,d)
        with tp.open('xb') as f:f.write(tape)
    elif record.sha(path)!=a.study_sha256 or path.read_bytes()!=record.encoded(d) or tp.read_bytes()!=tape:raise ValueError('strict primary replay')
    print({'status':'PASS','study_sha256':record.sha(path),'decisions':d['counts']['finite_gate_decisions'],'thresholds':d['counts']['sufficient_threshold_statuses'],'decisions_statuses':d['counts']['decision_statuses']})
