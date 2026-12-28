"""Complete pair/risk/stratum exports with exact rational source values."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/photon-affinity-v1'
OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE))
import record
FREEZE='3d822ea5e154f42703798ef16be2f46bb420f1ec7a600a81be2f045f2d581eb9'
STUDY='7a4eda15f7a39bad47a684e28ca5a4cbfdaede2c9b1a7912b9afd565b3638e52'
AUDIT='c8b57db34d0f731ea0c4d1167bf8fb5e2a84e97c26e96006866e197131b0c099'


def decimal_interval(interval):
    lo,hi=map(F,interval);s=10**12
    def show(v):return str(v//s)+'.'+str(v%s).zfill(12)
    return show((lo*s).__floor__()),show((hi*s).__ceil__())


def analyze():
    p=record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    d=record.load(STAGE/'results/study.json');a=record.load(STAGE/'results/audit.json')
    assert a['status']=='PASS' and a['study_sha256']==STUDY and a['summary']==d['summary']
    parent=record.load(OWNER/p['parent_report'])
    pairs=[]
    for row in d['pairs']:
        definition=parent['rows'][row['indices'][0]]['definition']
        pairs.append({'pair_index':row['pair_index'],'group':row['group'],'scheme':definition['scheme'],
                      'base_variance':definition['base_variance'],'first_image':row['indices'][0],'second_image':row['indices'][1],
                      'parent_DN_equal':row['parent_DN_equal'],'distance_lo':row['distance_bounds'][0],'distance_hi':row['distance_bounds'][1]})
    risks=[]
    for row in d['roles']:
        lo,hi=decimal_interval(row['binary_equal_prior_risk_bounds'])
        risks.append({'pair_index':row['pair_index'],'full_white_expected_photons_per_pixel':row['full_white_expected_photons_per_pixel'],
                      'affinity_lo':row['affinity_bounds'][0],'affinity_hi':row['affinity_bounds'][1],
                      'risk_lo':row['binary_equal_prior_risk_bounds'][0],'risk_hi':row['binary_equal_prior_risk_bounds'][1],
                      'risk_lo_outward':lo,'risk_hi_outward':hi,
                      **{'target_'+c['alpha'].replace('/','_'):c['status'] for c in row['targets']}})
    statuses=['TARGET_IMPOSSIBLE','IDEAL_COUNT_CLASSIFIER_EXISTS','UNRESOLVED']
    strata=[]
    for scheme in ['FIXED_GAUSSIAN','TRANSVERSE_VARIANCE_MATCHED']:
        for v in ['1/16','1/4','1','4']:
            selected={r['pair_index'] for r in pairs if r['scheme']==scheme and r['base_variance']==v}
            for n in p['full_white_expected_photons_per_pixel']:
                for t in p['binary_equal_prior_error_targets']:
                    counts={s:sum(c['status']==s for r in d['roles'] if r['pair_index'] in selected and r['full_white_expected_photons_per_pixel']==n for c in r['targets'] if c['alpha']==t) for s in statuses}
                    assert sum(counts.values())==len(selected)==72
                    strata.append({'scheme':scheme,'base_variance':v,'full_white_expected_photons_per_pixel':n,'alpha':t,'pairs':72,**counts})
    exposures=[{'full_white_expected_photons_per_pixel':n,'alpha':t,'pairs':576,**d['summary']['by_exposure'][str(n)][t]}
               for n in p['full_white_expected_photons_per_pixel'] for t in p['binary_equal_prior_error_targets']]
    tables={'photon-affinity-pairs.csv':pairs,'photon-affinity-risks.csv':risks,'photon-affinity-strata.csv':strata,'photon-affinity-exposures.csv':exposures}
    raw={}
    for name,rows in tables.items():
        f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);raw[name]=f.getvalue().encode()
    result={'status':'PASS','version':record.VERSION,'freeze_sha256':FREEZE,'study_sha256':STUDY,'audit_sha256':AUDIT,
            'summary':d['summary'],'CSV_rows':{k:len(v) for k,v in tables.items()},'CSV_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},
            'limits':d['limits'],'physical_validation':False,'calibrated_camera_exposure':False}
    return result,tables,raw


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    result,tables,raw=analyze()
    for name,data in raw.items():
        if args.check:assert (OUT/name).read_bytes()==data
        else:
            with (OUT/name).open('xb') as f:f.write(data)
    path=OUT/'photon-affinity-analysis.json'
    if args.check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','CSV_rows':result['CSV_rows'],'summary':result['summary']})
