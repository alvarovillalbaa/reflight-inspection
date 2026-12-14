"""Transport known certificates over nested policy budgets and test shorter gates."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from hashlib import sha256
import io
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LIKELIHOOD = HERE.parent/'gate-likelihood-v1'
sys.path.insert(0,str(LIKELIHOOD))
from likelihood import risk
from likelihood_source import EXISTS, IMPOSSIBLE, UNRESOLVED, groups, need, record, source
sys.path.remove(str(LIKELIHOOD))


def intake(protocol):
    owner = HERE.parents[1]
    for name,digest in protocol['source_files_sha256'].items():
        need(record.sha(owner/name)==digest,f'accepted likelihood input {name}')
    known, audit = (record.load(LIKELIHOOD/'results'/f'{k}.json') for k in ('study','audit'))
    freeze = record.load(LIKELIHOOD/'freeze.json')
    precedent = record.load(LIKELIHOOD/'protocol.json')
    need(freeze['version']==precedent['version'] and freeze['source_files_sha256']==precedent['source_files_sha256'],
         'accepted likelihood protocol')
    for key,pin in freeze['files_sha256'].items():
        need(record.sha(LIKELIHOOD/key)==pin,'unchanged likelihood implementation')
    pin = protocol['source_files_sha256']['successors/gate-likelihood-v1/freeze.json']
    need(known['status']==audit['status']=='PASS' and known['counts']==audit['counts'] and
         known['freeze_sha256']==audit['freeze_sha256']==pin,'accepted likelihood study')
    raw = record.tape(LIKELIHOOD/'results/decisions.csv.gz')
    need(sha256(raw).hexdigest()==known['canonical_grid_sha256'],'accepted likelihood grid bytes')
    pairs,images,original = source(precedent)
    rows = []
    for before,line in zip(original,csv.DictReader(io.StringIO(raw.decode('ascii'))),strict=True):
        key = (int(line['row']),int(line['pair']),int(line['E']),int(line['K']),line['alpha'],line['earlier'])
        need(key==before,'same parent decision identity')
        rows.append((*key[:4],Q(key[4]),line['status']))
    need(len(rows)==protocol['grid_decisions'] and
         dict(Counter(r[-1] for r in rows))==known['counts']['decision_statuses'],'same audited denominator')
    return precedent,pairs,images,rows


def inherited_by_budget(rows):
    supports = defaultdict(lambda: {EXISTS:[],IMPOSSIBLE:[]})
    for index,pair,E,K,alpha,status in rows:
        if status!=UNRESOLVED:
            supports[pair][status].append((index,E,K,alpha))
    found = {}
    for index,pair,E,K,alpha,status in rows:
        donors = supports[pair]
        existence = next((i for i,e,k,a in donors[EXISTS] if e<=E and k<=K and a<=alpha),None)
        exclusion = next((i for i,e,k,a in donors[IMPOSSIBLE] if e>=E and k>=K and a>=alpha),None)
        need(existence is None or exclusion is None,'nested budgets cannot contradict')
        if status==UNRESOLVED and (existence is not None or exclusion is not None):
            found[index] = (EXISTS,existence) if existence is not None else (IMPOSSIBLE,exclusion)
    return found


def exposure_keys(protocol, rows, inherited):
    selected = set()
    for index,pair,E,K,_,before in rows:
        if before==UNRESOLVED and index not in inherited:
            for t in map(Q,protocol['probe_gate_exposures']):
                spent = K*t
                if spent<E:
                    need(spent.denominator==1,'exact total exposure admitted')
                    selected.add((pair,int(spent),K))
    return sorted(selected)


def probes(protocol, inputs, inherited, independent=False):
    precedent,pairs,images,rows = inputs
    results = {}
    loaded = None
    for pair,E,K in exposure_keys(protocol,rows,inherited):
        if loaded!=pair:
            pixels = groups(pairs[pair],images,precedent['pixels_per_image'],independent)
            loaded = pair
        results[pair,E,K] = risk(precedent,pixels,E,K,audit=independent)
    return results


def make_report(protocol, pin, inputs):
    precedent,_,_,rows = inputs
    inherited = inherited_by_budget(rows)
    cards = probes(protocol,inputs,inherited)
    by_pair = defaultdict(list)
    for pair,E,K in cards:
        by_pair[pair].append((pair,E,K))
    basis = 10**precedent['reported_probability_places']
    output = io.StringIO()
    writer = csv.writer(output,lineterminator='\n')
    writer.writerow(['row','pair','E','K','alpha','earlier','budget_source_row','shorter_card','status'])
    status_counts,refinements = Counter(),Counter()
    for index,pair,E,K,alpha,before in rows:
        after = before
        donor = key = ''
        possible = next((candidate for candidate in by_pair[pair] if candidate[1]<=E and candidate[2]<=K
                        and cards[candidate][1][1]<=alpha*basis),None)
        if index in inherited:
            after,donor = inherited[index]
            refinements['by_budget_'+after] += 1
        if possible is not None:
            need(after!=IMPOSSIBLE,'shortened witness contradicts an exclusion')
            if after==UNRESOLVED:
                after,key = EXISTS,card_name(possible)
                refinements['by_shorter_uniform_probe'] += 1
        status_counts[after] += 1
        writer.writerow([index,pair,E,K,str(alpha),before,donor,key,after])
    payload = output.getvalue().encode('ascii')
    result = {'status':'PASS','version':protocol['version'],'freeze_sha256':pin,'counts':{
        'grid_decisions':len(rows),'decision_statuses':dict(status_counts),'refinements':dict(refinements),
        'shorter_uniform_cards':len(cards)},'cards':{card_name(k):v for k,v in cards.items()},
        'canonical_grid_sha256':sha256(payload).hexdigest(),'new_measurements':0,'physical_validation':False}
    return result,payload


def card_name(key):
    return '/'.join(map(str,key))


def audit(protocol,result,tape):
    inputs = intake(protocol)
    precedent,_,_,rows = inputs
    buckets = defaultdict(list)
    for row in rows:
        buckets[row[1]].append(row)
    inherited = {}
    for index,pair,E,K,alpha,before in rows:
        if before!=UNRESOLVED:
            continue
        allowed = []
        for row,_,e,k,a,status in buckets[pair]:
            if ((status==EXISTS and E>=e and K>=k and alpha>=a) or
                (status==IMPOSSIBLE and E<=e and K<=k and alpha<=a)):
                allowed.append((row,status))
        if allowed:
            need(len({status for _,status in allowed})==1,'independent monotone agreement')
            row,status = min(allowed)
            inherited[index] = status,row
    finer = probes(protocol,inputs,inherited,independent=True)
    need(set(map(card_name,finer))==result['cards'].keys(),'same shorter assignments')
    by_pair = defaultdict(list)
    for tag,(method,interval) in finer.items():
        earlier,(lower,upper) = result['cards'][card_name(tag)]
        need(earlier==method and lower<=interval[0]<=interval[1]<=upper,'finer bounds on shorter-gate risk')
        by_pair[tag[0]].append((tag,upper))
    basis = 10**precedent['reported_probability_places']
    outcomes = Counter()
    refinements = Counter()
    reader = csv.DictReader(io.StringIO(tape.decode('ascii')))
    for index,pair,E,K,alpha,before in rows:
        rec = next(reader)
        need((rec['row'],rec['pair'],rec['E'],rec['K'],rec['alpha'],rec['earlier'])==
             (str(index),str(pair),str(E),str(K),str(alpha),before),'independent grid identity')
        if index in inherited:
            after,ref = inherited[index]
            need(rec['budget_source_row']==str(ref) and not rec['shorter_card'],'verified nested policy classes')
            refinements['by_budget_'+after] += 1
        else:
            need(not rec['budget_source_row'],'only valid budget transfers')
            possible = [tag for tag,upper in by_pair[pair] if tag[1]<=E and tag[2]<=K and upper<=basis*alpha]
            if possible and before==UNRESOLVED:
                tag = min(possible)
                need(rec['shorter_card']==card_name(tag) and finer[tag][1][1]<=basis*alpha,
                     'independent shortened witness')
                after = EXISTS
                refinements['by_shorter_uniform_probe'] += 1
            else:
                need(not rec['shorter_card'] and (not possible or before!=IMPOSSIBLE),'preserved source status')
                after = before
        need(rec['status']==after,'complete audited role disposition')
        outcomes[after] += 1
    need(next(reader,None) is None and dict(outcomes)==result['counts']['decision_statuses'] and
         dict(refinements)==result['counts']['refinements'],'complete audited counts')
    return {'status':'PASS','counts':result['counts'],'freeze_sha256':result['freeze_sha256'],
            'grid_checks':len(rows),'budget_transfers_checked':len(inherited),'shorter_probability_cards_checked':len(finer)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    cmd = cli.parse_args()
    path = HERE/'freeze.json'
    freeze = record.load(path)
    p = record.load(HERE/'protocol.json')
    need(record.sha(path)==cmd.freeze_sha256 and freeze['version']==p['version']
         and freeze['source_files_sha256']==p['source_files_sha256']
         and freeze['before_first_complete_matrix'],'externally pinned registered design')
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(HERE/name)==digest,'frozen analysis file')
    capture = cmd.mode=='capture'
    root = HERE/'results'
    if capture:
        root.mkdir()
        record.write(root/'first-attempt.json',{'freeze_sha256':cmd.freeze_sha256,'exclusive':True})
    report,tape = make_report(p,cmd.freeze_sha256,intake(p))
    if capture:
        record.write(root/'study.json',report)
        with (root/'decisions.csv.gz').open('xb') as stream:
            stream.write(record.compress(tape))
    else:
        need(record.encoded(report)==(root/'study.json').read_bytes() and tape==record.tape(root/'decisions.csv.gz'),
             'exact risk and grid replay')
    checked = audit(p,report,tape)
    if capture:
        record.write(root/'audit.json',checked)
    else:
        need(record.encoded(checked)==(root/'audit.json').read_bytes(),'exact audit replay')
    print(record.encoded({'status':'PASS','counts':report['counts'],'scientific_sha256':
                          {n:record.sha(root/f'{n}.json') for n in ('study','audit')}}).decode(),end='')


if __name__=='__main__':
    main()
