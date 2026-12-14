"""Lossless moment,resource,threshold and decision-grid presentations."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/split-exposure-v1';OUT=OWNER/'docs/results/2026/11-21'
sys.path.insert(0,str(STAGE))
import record
FREEZE='a908fa3cb340ba3a60f5b7b8a6cbec96db04b3b419e705278f693a611ea54912'
STUDY='e29c16ccabd7ad6d4f3bd10aa898199a95625f09b66b6ca4040e0aab2a19ea8d'
AUDIT='73cdabf1b41a27c16b5ec2e086e1aa6bb2cdabd9e8709431e04e32e552c9b91c'

def analyze():
    p=record.checked(FREEZE);d=record.load(STAGE/'results/study.json');a=record.load(STAGE/'results/audit.json')
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT and d['counts']==a['counts'] and a['study_sha256']==STUDY
    assert record.sha(STAGE/'results/decisions.json.gz')==d['decision_tape_sha256']
    images=[{'image_index':r['image_index'],'source_row_sha256':r['source_row_sha256'],'pixel_count':r['pixel_count'],'positive_intensity_lower':r['strict_positive_intensity_lower'],'sum_u_lower':r['sum_u'][0],'sum_u_upper':r['sum_u'][1],'sum_u_squared_lower':r['sum_u_squared'][0],'sum_u_squared_upper':r['sum_u_squared'][1]} for r in d['images']]
    exposures=[];thresholds=[]
    for e in d['exposures']:
        resources=e['expected_detected_crop_photons_under_hypotheses']
        exposures.append({'exposure_role':e['exposure_role'],'pair_index':e['pair_index'],'reference_exposure':e['reference_exposure'],'raw_risk_lower':e['accepted_raw_risk_bounds'][0],'raw_risk_upper':e['accepted_raw_risk_bounds'][1],'collision_K_lower':e['collision_coefficient_bounds'][0],'collision_K_upper':e['collision_coefficient_bounds'][1],'expected_photons_h0_lower':resources[0][0],'expected_photons_h0_upper':resources[0][1],'expected_photons_h1_lower':resources[1][0],'expected_photons_h1_upper':resources[1][1]})
        for c in e['targets']:
            n=c['accepted_necessary_gate_card'];s=c['sufficient']
            thresholds.append({'exposure_role':e['exposure_role'],'pair_index':e['pair_index'],'reference_exposure':e['reference_exposure'],'alpha':c['alpha'],'accepted_raw_status':c['accepted_raw_status'],'necessary_status':n['status'],'necessary_first_not_excluded':n.get('first_not_excluded'),'sufficient_status':s['status'],'sufficient_gate_count':s['gate_count'],'sufficient_upper_at_count':s['bound_at_count'],'sufficient_upper_at_previous':s['bound_at_previous']})
    grid=[]
    for E in p['reference_exposures']:
        for N in p['gate_counts']:
            for alpha in p['targets']:
                counts=d['counts']['by_exposure_gate_target'][f'{E}|{N}|{alpha}']
                grid.append({'reference_exposure':E,'gate_count':N,'alpha':alpha,'pairs':p['pairs'],**{status:counts.get(status,0) for status in ['TARGET_IMPOSSIBLE','UNIFORM_SPLIT_CLASSIFIER_EXISTS','UNRESOLVED']}})
    tables={'split-exposure-images.csv':images,'split-exposure-resources.csv':exposures,'split-exposure-thresholds.csv':thresholds,'split-exposure-grid.csv':grid};raw={}
    for name,rows in tables.items():
        f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);raw[name]=f.getvalue().encode()
    ranges={}
    for E in p['reference_exposures']:
        for alpha in p['targets']:
            values=sorted(r['sufficient_gate_count'] for r in thresholds if r['reference_exposure']==E and r['alpha']==alpha and r['sufficient_gate_count'] is not None)
            ranges[f'{E}|{alpha}']={'finite_sufficient_bounds':len(values),'minimum':min(values) if values else None,'maximum':max(values) if values else None}
    result={'status':'PASS','version':record.VERSION,'scientific_pins':{'freeze.json':FREEZE,'results/study.json':STUDY,'results/audit.json':AUDIT,'results/decisions.json.gz':d['decision_tape_sha256']},'counts':d['counts'],'sufficient_gate_ranges':ranges,'CSV_rows':{n:len(v) for n,v in tables.items()},'CSV_cells':{n:sum(len(r) for r in v) for n,v in tables.items()},'CSV_sha256':{n:hashlib.sha256(v).hexdigest() for n,v in raw.items()},'old_raw_and_necessary_cards_reused':True,'exact_optimal_gate_counts':False,'physical_validation':False,'limits':d['limits']}
    return result,raw

if __name__=='__main__':
    c=argparse.ArgumentParser();c.add_argument('--check',action='store_true');a=c.parse_args();d,raw=analyze()
    for n,b in raw.items():
        if a.check:assert (OUT/n).read_bytes()==b
        else:
            with (OUT/n).open('xb') as f:f.write(b)
    path=OUT/'split-exposure-analysis.json'
    if a.check:assert path.read_bytes()==record.encoded(d)
    else:record.write(path,d)
    print({'status':'PASS','CSV_rows':d['CSV_rows'],'sufficient_gate_ranges':d['sufficient_gate_ranges']})
