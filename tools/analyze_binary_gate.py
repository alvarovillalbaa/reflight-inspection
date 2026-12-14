"""Lossless pair/gate/threshold tables and descriptive certificate strata."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/binary-gate-v1'
OUT=OWNER/'docs/results/2026/11-21'
sys.path.insert(0,str(STAGE))
import record
FREEZE='c63ea312204dd0e8e9850658877bf3123f878cf03ddf6963d15c6ef175eeaf2c'
STUDY='fc9357887ad7a207ea60f5adbcd0fa825eb7704c14e71df9e5e9b8a3faa319ad'
AUDIT='dc08cbb876b2777b876948942d9f79a613cbb2cf5a087174a8bb52cedf1ce6a6'


def decimal_bounds(interval,digits=8):
    lo,hi=map(F,interval);s=10**digits
    def show(n):
        return str(n//s)+'.'+str(n%s).zfill(digits)
    return [show((lo*s).__floor__()),show((hi*s).__ceil__())]


def analyze():
    p=record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    d=record.load(STAGE/'results/study.json');a=record.load(STAGE/'results/audit.json')
    assert a['status']=='PASS' and a['summary']==d['summary'] and a['study_sha256']==STUDY
    source=record.load(OWNER/p['parent_report'])
    pairs=[];cards=[];queries=[]
    for r in d['pairs']:
        definition=source['rows'][r['indices'][0]]['definition']
        pairs.append({'pair_index':r['pair_index'],'group':r['group'],'scheme':definition['scheme'],
                      'base_variance':definition['base_variance'],'first_image':r['indices'][0],'second_image':r['indices'][1],
                      'parent_DN_equal':r['parent_DN_equal'],'status':r['status'],'theta_upper':r['theta_upper'],
                      'one_gate_affinity_lower':r['one_gate_affinity_lower']})
        cards += [{'pair_index':r['pair_index'],**c} for c in r['necessary_gate_cards']]
    for r in d['roles']:
        for c in r['targets']:
            q=c['square_affinity_certificate']
            queries.append({'pair_index':r['pair_index'],'independent_gates':r['independent_gates'],
                            'alpha':c['alpha'],'status':c['status'],'power_bits':c['power_bits'],
                            'square_affinity_lower':q[0] if q else None,'square_affinity_upper':q[1] if q else None,
                            'risk_lower':c['risk_lower']})
    strata=[]
    statuses=['TARGET_IMPOSSIBLE_ALL_EXPOSURES','BOUND_NOT_EXCLUDING','UNRESOLVED_ARITHMETIC','UNSUPPORTED_NONPOSITIVE_INTENSITY']
    for scheme in p.get('source_schemes',['FIXED_GAUSSIAN','TRANSVERSE_VARIANCE_MATCHED']):
        for v in ['1/16','1/4','1','4']:
            selected={r['pair_index'] for r in pairs if r['scheme']==scheme and r['base_variance']==v}
            assert len(selected)==72
            for k in p['gate_budgets']:
                for t in p['binary_equal_prior_error_targets']:
                    counts={s:sum(r['status']==s for r in queries if r['pair_index'] in selected and r['independent_gates']==k and r['alpha']==t) for s in statuses}
                    assert sum(counts.values())==72
                    strata.append({'scheme':scheme,'base_variance':v,'independent_gates':k,'alpha':t,'pairs':72,**counts})
    tables={'binary-gate-pairs.csv':pairs,'binary-gate-thresholds.csv':cards,'binary-gate-queries.csv':queries,'binary-gate-strata.csv':strata}
    raw={}
    for name,rows in tables.items():
        f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);raw[name]=f.getvalue().encode()
    ranges={}
    for target in p['binary_equal_prior_error_targets']:
        values=sorted(c['first_not_excluded'] for c in cards if c['alpha']==target and c['status']=='CERTIFICATE_THRESHOLD')
        ranges[target]={'finite_certificate_thresholds':len(values),'minimum':min(values),'median_bounds':[values[(len(values)-1)//2],values[len(values)//2]],'maximum':max(values)}
    result={'status':'PASS','version':record.VERSION,'scientific_pins':{'freeze':FREEZE,'study':STUDY,'audit':AUDIT},
            'summary':d['summary'],'necessary_gate_threshold_ranges':ranges,
            'sharp_scalar_constant_outward':decimal_bounds(d['constant_certificate']['sharp_scalar_constant_bounds']),
            'CSV_rows':{k:len(v) for k,v in tables.items()},'CSV_cells':{k:sum(len(r) for r in v) for k,v in tables.items()},
            'CSV_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},
            'limits':d['limits'],'physical_validation':False,'sufficient_gate_budget_established':False}
    return result,raw


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
    result,raw=analyze()
    for name,data in raw.items():
        if args.check:assert (OUT/name).read_bytes()==data
        else:
            with (OUT/name).open('xb') as f:f.write(data)
    path=OUT/'binary-gate-analysis.json'
    if args.check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','CSV_rows':result['CSV_rows'],'necessary_gate_threshold_ranges':result['necessary_gate_threshold_ranges']})
