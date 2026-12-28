"""Capture and independently replay the adaptive binary gate grid."""

import argparse
import csv
import io
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256

from inputs import EXISTS, HERE, IMPOSSIBLE, load_inputs, matching_rows, need, record
from bounds import bounds, darkest
from check_bounds import verify


def study(p, pin, inputs):
    parent,images,constant,previous,ancestor = inputs
    minimum_by_index = {im['index']:darkest(im) for im in images}
    minima = [min(minimum_by_index[i] for i in pair['indices']) for pair in parent['pairs']]
    rootlo = Q(constant['root_bounds'][0])
    cap = Q(constant['sharp_scalar_constant_bounds'][1])
    logs = record.original('kernel')
    alphas = list(map(Q,p['targets']))
    thresholds = {str(a): [v/2 for v in logs.target_constant(2*a*(1-a))] for a in alphas}
    counts = Counter()
    changes = Counter()
    source_reasons = Counter()
    by_resource = Counter()
    new_roles = []
    current = None
    tape = io.StringIO()
    writer = csv.writer(tape,lineterminator='\n')
    writer.writerow(['row','pair','E','K','alpha','prior_status','prior_reasons','new_obstruction',
                     'F_upper','squared_affinity_exponent_upper','status'])
    for index,pair,E,K,alpha,prior,reasons in matching_rows(p,parent,previous,ancestor):
        if current!=(pair,E,K):
            D = Q(parent['pairs'][pair]['distance_interval'][1])
            F,L = bounds(E,K,D,minima[pair],rootlo,cap,p)
            current = pair,E,K
        ruled = L < thresholds[alpha][0]
        final = IMPOSSIBLE if ruled or prior==IMPOSSIBLE else prior
        need(not (ruled and prior==EXISTS),'contradiction with fixed uniform witness')
        if final!=prior:
            by_resource[f'{E}/{K}/{alpha.replace("/",":")}'] += 1
            new_roles.append(index)
        counts[final] += 1
        changes[f'{prior} -> {final}'] += 1
        source_reasons.update(reasons)
        writer.writerow([index,pair,E,K,alpha,prior,'|'.join(reasons),int(ruled),str(F),str(L),final])
    raw = tape.getvalue().encode('ascii')
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':{
        'grid_decisions':sum(counts.values()), 'decision_statuses':dict(counts),'status_transitions':dict(changes),
        'inherited_exclusion_reasons':dict(source_reasons),'newly_excluded':len(new_roles)},
        'newly_excluded_row_ids':new_roles,'new_exclusions_by_resource':dict(by_resource),
        'risk_exponent_thresholds':thresholds,'pair_minimum_intensity_lower':minima,
        'canonical_grid_sha256':sha256(raw).hexdigest(),'new_measurements':0,
        'physical_validation':False,'operating_authority':'none'},raw


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    freeze_path = HERE/'freeze.json'
    need(record.sha(freeze_path)==args.freeze_sha256,'external freeze pin')
    freeze = record.load(freeze_path)
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(HERE/name)==digest,'frozen file: '+name)
    protocol = record.load(HERE/'protocol.json')
    need(freeze['version']==protocol['version'] and freeze['source_files_sha256']==protocol['source_files_sha256']
         and freeze['before_first_complete_matrix'],'preserve frozen design')
    out = HERE/'results'
    capture = args.mode=='capture'
    if capture:
        record.write(out/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'exclusive':True})
    inputs = load_inputs(protocol)
    result,raw = study(protocol,args.freeze_sha256,inputs)
    path = out/'decisions.csv.gz'
    if capture:
        record.write(out/'study.json',result)
        with path.open('xb') as file:
            file.write(record.compress(raw))
    else:
        need(record.encoded(result)==(out/'study.json').read_bytes() and raw==record.tape(path),'exact study replay')
    audit = verify(protocol,result,raw,inputs)
    if capture:
        record.write(out/'audit.json',audit)
    else:
        need(record.encoded(audit)==(out/'audit.json').read_bytes(),'exact audit replay')
    print(record.encoded({'status':'PASS','counts':result['counts'],'scientific_sha256':
                          {k:record.sha(out/f'{k}.json') for k in ('study','audit')}}).decode(),end='')


if __name__=='__main__':
    main()
