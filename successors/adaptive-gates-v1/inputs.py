"""Match the frozen Gaussian pairs, exposure cards and prior grid."""

from collections import Counter
from pathlib import Path
import csv
import hashlib
import io
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'gate-affinity-v1.0.2'
sys.path.insert(0,str(PARENT))
import record

IMPOSSIBLE = 'TARGET_IMPOSSIBLE'
EXISTS = 'UNIFORM_SPLIT_CLASSIFIER_EXISTS'
UNRESOLVED = 'UNRESOLVED'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def load_inputs(p):
    pins = p['source_files_sha256']
    for name, digest in pins.items():
        path = OWNER/name
        need(path.resolve().is_relative_to(OWNER) and not path.is_symlink() and record.sha(path)==digest,
             'source hash: '+name)
    parent = record.checked(pins['successors/gate-affinity-v1.0.2/freeze.json'])
    for key in ('pairs','pixels_per_image','reference_exposures','gate_counts','targets'):
        need(parent[key]==p[key], 'unchanged registered grid: '+key)
    study, audit = (record.load(PARENT/'results'/f'{name}.json') for name in ('study','audit'))
    need(study['status']==audit['status']=='PASS' and study['counts']==audit['counts']
         and audit['study_sha256']==record.sha(PARENT/'results/study.json'), 'accepted uniform evidence')
    raw = record.tape(PARENT/'results/decisions.csv.gz')
    need(hashlib.sha256(raw).hexdigest()==study['decisions']['canonical_sha256'], 'accepted canonical grid')
    previous = list(csv.DictReader(io.StringIO(raw.decode('ascii'))))
    ancestor = record.old_decisions()
    need(dict(Counter(r['status'] for r in previous))==study['counts']['decision_statuses'], 'full source grid statuses')
    gaussian = record.gaussian()
    binary = record.load(HERE.parent/'binary-gate-v1/results/study.json')
    need(len(gaussian['rows'])==len(study['pairs'])==p['pairs'],'all source images and pairs')
    return study, gaussian['rows'], binary['constant_certificate'], previous, ancestor


def matching_rows(p, study, previous, ancestor):
    index = 0
    for exposure in study['exposures']:
        role,E = exposure['exposure_role'],exposure['reference_exposure']
        pair = exposure['pair_index']
        expected_pair, offset = divmod(role,len(p['reference_exposures']))
        need((pair,E)==(expected_pair,p['reference_exposures'][offset]),'source pair and exposure')
        for K in p['gate_counts']:
            for alpha in p['targets']:
                row,old = previous[index],ancestor[index]
                need((int(row['row']),int(row['role']),int(row['gates']),row['alpha'])==(index,role,K,alpha)
                     and (old['row_id'],old['exposure_role'],old['gate_count'],old['alpha'])==(index,role,K,alpha)
                     and old['status']==row['parent_status'], 'matched prior row and identity')
                reasons = old['exclusion_reasons']
                need(set(reasons)<={'RAW_INFORMATION_AT_FIXED_EXPOSURE','BINARY_GATE_COUNT_AT_ANY_EXPOSURE'}
                     and (row['status']==IMPOSSIBLE)==bool(reasons), 'inherited exclusion proof')
                yield index,pair,E,K,alpha,row['status'],reasons
                index += 1
    need(index==len(previous)==len(ancestor)==study['counts']['grid_decisions'],'complete grid')
