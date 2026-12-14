"""Capture and independently replay the likelihood-ratio risk grid."""

import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
from hashlib import sha256
import io
from itertools import groupby

from likelihood import risk
from likelihood_source import EXISTS, HERE, IMPOSSIBLE, UNRESOLVED, groups, need, record, source


def card_key(pair, exposure, gates):
    return f'{pair}/{exposure}' if gates is None else f'{pair}/{exposure}/{gates}'


def cards(protocol, inputs, independent=False):
    pairs,images,roles = inputs
    raw,uniform = {},{}
    past = (row for row in roles if row[-1]==UNRESOLVED)
    for index, rows in groupby(past,key=lambda row:row[1]):
        pixels = groups(pairs[index],images,protocol['pixels_per_image'],independent)
        for _,_,E,K,_,_ in rows:
            raw_key,gate_key = card_key(index,E,None),card_key(index,E,K)
            if raw_key not in raw:
                raw[raw_key] = risk(protocol,pixels,E,None,audit=independent)
            if gate_key not in uniform:
                uniform[gate_key] = risk(protocol,pixels,E,K,audit=independent)
    return raw,uniform


def study(protocol,pin,inputs):
    _,_,roles = inputs
    raw,uniform = cards(protocol,inputs)
    basis = 10**protocol['reported_probability_places']
    statuses,transitions,resources = Counter(),Counter(),Counter()
    evidence = Counter()
    out = io.StringIO()
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['row','pair','E','K','alpha','earlier','raw_key','uniform_key',
                     'uniform_excluded','status'])
    for index,pair,E,K,alpha,before in roles:
        after = before
        raw_key = gate_key = ''
        uniform_excluded = 0
        if before==UNRESOLVED:
            threshold = Q(alpha)*basis
            raw_key,gate_key = card_key(pair,E,None),card_key(pair,E,K)
            raw_lo,_ = raw[raw_key][1]
            uniform_lo,uniform_hi = uniform[gate_key][1]
            if raw_lo>threshold:
                after = IMPOSSIBLE
                evidence['new_raw_exclusions'] += 1
            if uniform_hi<=threshold:
                need(after!=IMPOSSIBLE,'uniform witness cannot contradict raw impossibility')
                after = EXISTS
                evidence['new_uniform_existence'] += 1
            uniform_excluded = int(uniform_lo>threshold)
            evidence['open_roles_with_uniform_exclusion'] += uniform_excluded and after==UNRESOLVED
            evidence['uniform_excluded_on_tested_roles'] += uniform_excluded
        statuses[after] += 1
        transitions[f'{before} -> {after}'] += 1
        if before!=after:
            resources[f'{E}/{K}/{alpha.replace("/",":")}/{after}'] += 1
        writer.writerow([index,pair,E,K,alpha,before,raw_key,gate_key,uniform_excluded,after])
    tape = out.getvalue().encode('ascii')
    return {'status':'PASS','version':protocol['version'],'freeze_sha256':pin,'counts':{
        'grid_decisions':sum(statuses.values()),'decision_statuses':dict(statuses),'transitions':dict(transitions),
        'earlier_unresolved':protocol['earlier_unresolved'],'raw_risk_cards':len(raw),'uniform_risk_cards':len(uniform),
        'uniform_all_clicks_cards':sum(method=='all_clicks' for method,_ in uniform.values()),**dict(evidence)},
        'refinements_by_resource':dict(resources),'raw':raw,'uniform':uniform,'probability_ticks':basis,
        'canonical_grid_sha256':sha256(tape).hexdigest(),'new_measurements':0,'physical_validation':False,
        'operating_authority':'none'},tape


def audit(protocol,result,tape):
    inputs = source(protocol)
    _,_,roles = inputs
    raw,uniform = cards(protocol,inputs,independent=True)
    tested = 0
    basis = result['probability_ticks']
    for name,finer in (('raw',raw),('uniform',uniform)):
        emitted = result[name]
        need(finer.keys()==emitted.keys(),'same risk card support')
        for key,(method,interval) in finer.items():
            original,(lo,hi) = emitted[key]
            need(lo<=interval[0]<=interval[1]<=hi and original==method,
                 f'finer directed recomputation inside recorded interval: {name}/{key}')
            need(0<=lo<=hi<=basis//2,'valid equal-prior risk interval')
    for row,role in zip(csv.DictReader(io.StringIO(tape.decode('ascii'))),roles,strict=True):
        index,pair,E,K,alpha,old = role
        need((row['row'],row['pair'],row['E'],row['K'],row['alpha'],row['earlier'])==
             (str(index),str(pair),str(E),str(K),alpha,old),'same admitted grid identity')
        if old!=UNRESOLVED:
            need(row['status']==old and not row['raw_key'] and not row['uniform_key']
                 and row['uniform_excluded']=='0','retained earlier disposition')
            continue
        tested += 1
        r,u = card_key(pair,E,None),card_key(pair,E,K)
        cut = Q(alpha)*basis
        need((r,u)==(row['raw_key'],row['uniform_key']),'same risk card references')
        rl,_ = result['raw'][r][1]
        ul,uh = result['uniform'][u][1]
        actual = IMPOSSIBLE if rl>cut else EXISTS if uh<=cut else UNRESOLVED
        need(row['status']==actual and row['uniform_excluded']==str(int(ul>cut)),'strict target check')
        if actual==IMPOSSIBLE:
            need(raw[r][1][0]>cut,'independent adaptive exclusion')
        if actual==EXISTS:
            need(uniform[u][1][1]<=cut,'independent uniform likelihood witness')
    need(tested==protocol['earlier_unresolved'],'all earlier unresolved roles tested')
    return {'status':'PASS','counts':result['counts'],'freeze_sha256':result['freeze_sha256'],
            'grid_checks':len(roles),'reopened_role_checks':tested,'raw_cards_checked':len(raw),
            'uniform_cards_checked':len(uniform),'arithmetic':'Alternate mean and weighted third moments at finer precision'}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    freeze_path = HERE/'freeze.json'
    need(record.sha(freeze_path)==args.freeze_sha256,'external freeze pin')
    freeze = record.load(freeze_path)
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(HERE/name)==digest,f'frozen implementation {name}')
    protocol = record.load(HERE/'protocol.json')
    need(freeze['version']==protocol['version'] and freeze['source_files_sha256']==protocol['source_files_sha256']
         and freeze['before_first_complete_matrix'],'unchanged registered design')
    path = HERE/'results'
    capture = args.mode=='capture'
    if capture:
        path.mkdir()
        record.write(path/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'exclusive':True})
    result,tape = study(protocol,args.freeze_sha256,source(protocol))
    if capture:
        record.write(path/'study.json',result)
        with (path/'decisions.csv.gz').open('xb') as stream:
            stream.write(record.compress(tape))
    else:
        need(record.encoded(result)==(path/'study.json').read_bytes() and tape==record.tape(path/'decisions.csv.gz'),
             'exact grid replay')
    checked = audit(protocol,result,tape)
    if capture:
        record.write(path/'audit.json',checked)
    else:
        need(record.encoded(checked)==(path/'audit.json').read_bytes(),'exact audit replay')
    print(record.encoded({'status':'PASS','counts':result['counts'],'scientific_sha256':
                          {k:record.sha(path/f'{k}.json') for k in ('study','audit')}}).decode(),end='')


if __name__=='__main__':
    main()
