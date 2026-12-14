"""Frozen complete known-pair affinity grid and resource theorem brackets."""
import argparse
from collections import Counter
from fractions import Fraction as F
import time
import kernel
import record

def run(p):
    began = time.monotonic()
    parent, gaussian = record.parent(), record.gaussian()
    old = record.old_decisions()
    maxima = [{'image_index': i, 'maximum_u_interval': kernel.maximum(row)} for i, row in enumerate(gaussian['rows'])]
    assert len(maxima) == p['images'] == 576 and len(parent['pairs']) == p['pairs'] == 576
    constants = {alpha: kernel.target_constant(F(alpha)) for alpha in p['targets']}
    pairs, exposures, decisions = [], [], []
    changes, statuses, thresholds = Counter(), Counter(), Counter()
    finite = improved = 0
    for pair in parent['pairs']:
        i, j = pair['indices']
        M = max(maxima[i]['maximum_u_interval'][1], maxima[j]['maximum_u_interval'][1])
        pairs.append({'pair_index': pair['pair_index'], 'indices': pair['indices'], 'parent_DN_equal': pair['parent_DN_equal'],
                      'distance_interval': pair['accepted_raw_distance_bounds'], 'maximum_u_upper': M})
    for role in parent['exposures']:
        E = role['reference_exposure']
        pair = pairs[role['pair_index']]
        D, M = F(pair['distance_interval'][0]), pair['maximum_u_upper']
        cards = []
        for target in role['targets']:
            alpha = target['alpha']
            card = kernel.threshold(E, D, M, F(alpha))
            previous = target['sufficient']
            old_n = previous['gate_count']
            n = card['upper_gate']
            if n is not None:
                finite += 1
                improved += old_n is not None and n < old_n
            cards.append({'alpha': alpha, 'accepted_raw_status': target['accepted_raw_status'],
                          'old_sufficient_status': previous['status'], 'old_sufficient_gate': old_n,
                          'new_threshold': card, 'strictly_smaller_sufficient_count': n is not None and old_n is not None and n < old_n})
            thresholds[card['status']] += 1
        exposure = {'exposure_role': role['exposure_role'], 'pair_index': role['pair_index'], 'reference_exposure': E, 'targets': cards}
        exposures.append(exposure)
        for N in p['gate_counts']:
            bound = kernel.risk(E, D, M, N)
            for alpha in p['targets']:
                row = old[len(decisions)]
                assert (row['row_id'], row['exposure_role'], row['gate_count'], row['alpha']) == (len(decisions), role['exposure_role'], N, alpha)
                status, upper = kernel.decision(row, bound['affinity_risk_upper'])
                statuses[status] += 1
                changes[row['status']+' -> '+status] += 1
                decisions.append([row['row_id'], role['exposure_role'], N, alpha, row['status'], status,
                                  row['upper_risk_bound'], str(bound['affinity_risk_upper']), str(upper),
                                  *map(str, bound['contraction_interval'])])
        assert time.monotonic()-began < p['phase_wall_seconds']
    lines = ['row,role,gates,alpha,parent_status,status,parent_upper,affinity_upper,combined_upper,h_lower,h_upper']
    lines += [','.join(map(str, r)) for r in decisions]
    raw = ('\n'.join(lines)+'\n').encode()
    tape = record.compress(raw)
    counts = {'images': 576, 'pixels': 589824, 'pairs': 576, 'parent_DN_equal_pairs': sum(c['parent_DN_equal'] for c in pairs),
              'exposure_roles': len(exposures), 'threshold_roles': len(exposures)*len(p['targets']), 'finite_theorem_thresholds': finite,
              'strictly_smaller_sufficient_counts': improved, 'grid_decisions': len(decisions),
              'threshold_statuses': dict(sorted(thresholds.items())), 'decision_statuses': dict(sorted(statuses.items())),
              'matched_status_changes': dict(sorted(changes.items()))}
    return {'status': 'PASS', 'version': record.VERSION, 'parent_pins': record.PINS,
            'source_maxima': maxima, 'pairs': pairs, 'target_exponent_intervals': constants, 'exposures': exposures,
            'counts': counts, 'decisions': {'path': 'results/decisions.csv.gz', 'canonical_sha256': record.hashlib.sha256(raw).hexdigest(),
                                           'gzip_sha256': record.hashlib.sha256(tape).hexdigest(), 'canonical_bytes': len(raw), 'gzip_bytes': len(tape)},
            'uniform_schedule_only': True, 'theorem_threshold_is_actual_optimal_budget': False,
            'limits': p['limits'], 'units': p['units']}, raw

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    d, raw = run(p)
    path = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(path, d)
        with (record.HERE/'results/decisions.csv.gz').open('xb') as f:
            f.write(record.compress(raw))
    else:
        assert record.sha(path) == args.study_sha256 and record.load(path) == record.pack(d)
        assert record.tape(record.HERE/'results/decisions.csv.gz') == raw
    print(record.encoded({'status': 'PASS', 'study_sha256': record.sha(path), 'counts': d['counts']}).decode(), end='')
