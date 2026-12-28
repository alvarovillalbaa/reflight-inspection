"""Independent integer pixel scan,positive exponential and resource endpoint audit."""
import argparse
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import sys
import time
import record

def maximum(row):
    A = 1 << row['axis_bits']
    assert row['axis_bits'] == 80
    c = F(row['definition']['contrast'])
    assert c.denominator == 1 and 0 <= c <= 240
    denominator = 255*A*A
    lower = upper = -1
    count = 0
    for y in row['axes']['y']:
        for x in row['axes']['x']:
            assert 0 <= x[0] <= x[1] <= A and 0 <= y[0] <= y[1] <= A
            lo, hi = 240*A*A-int(c)*x[1]*y[1], 240*A*A-int(c)*x[0]*y[0]
            assert 0 < lo <= hi < denominator
            lower, upper = max(lower, lo), max(upper, hi)
            count += 1
    assert count == 1024
    return [F(lower, denominator), F(upper, denominator)]

def log_interval(alpha, interval):
    lo, hi = map(F, interval)
    assert 0 < lo <= hi and 0 < alpha < F(1, 2)
    arithmetic = record.arithmetic(secondary=True)
    assert arithmetic.exp_bound(lo/2)[0] >= 2*alpha
    assert arithmetic.exp_bound(hi/2)[1] <= 2*alpha

@lru_cache(maxsize=65536)
def contraction(z):
    z = F(z)
    assert z >= 0
    if not z:
        return F(1), F(1)
    linear = max(F(0), 1-z/2)
    a, b = record.arithmetic(secondary=True).exp_bound(z)
    if b == 1:
        return linear, F(1)
    return max(linear, z*a/(1-a)), min(F(1), z*b/(1-b))

def check_h(z, interval):
    lo, hi = map(F, interval)
    a, b = contraction(z)
    assert 0 <= lo <= a <= b <= hi <= 1
    return lo, hi

def threshold(card, q, EM, alpha, constant):
    k = list(map(F, constant))
    if q <= k[1]:
        assert card == {'status': 'NO_CERTIFIED_STRICT_RAW_AFFINITY_MARGIN', 'lower_gate': None, 'upper_gate': None,
                        'lower_contraction': None, 'upper_contraction': None, 'linear_seed_gate': None}
        return
    assert card['status'] == 'FINITE_SUFFICIENT_THEOREM_BRACKET'
    a, b = card['lower_gate'], card['upper_gate']
    assert type(a) is int and type(b) is int and 0 <= a < b
    seed = card['linear_seed_gate']
    # Verify the analytic ceiling by multiplication,not the primary ceil call.
    numerator, denominator = q*EM, 2*(q-k[1])
    assert type(seed) is int and seed >= 1 and seed*denominator >= numerator
    assert seed == 1 or (seed-1)*denominator < numerator
    assert b <= seed
    upper_h = check_h(EM/b, card['upper_contraction'])
    assert q*upper_h[0] >= k[1]
    assert record.arithmetic(secondary=True).exp_bound(q*upper_h[0]/2)[1]/2 <= alpha
    if a:
        lower_h = check_h(EM/a, card['lower_contraction'])
        assert q*lower_h[1] < k[0]
    else:
        assert card['lower_contraction'] is None

def verify(d, raw, p):
    forbidden = {record.HERE/'kernel.py', record.HERE/'study.py', record.OWNER/'successors/photon-affinity-v1/kernel.py'}
    assert all(not getattr(m, '__file__', None) or Path(m.__file__).resolve() not in forbidden for m in list(sys.modules.values()))
    began = time.monotonic()
    assert d['status'] == 'PASS' and d['version'] == record.VERSION and d['parent_pins'] == record.PINS
    assert d['limits'] == p['limits'] and d['units'] == p['units']
    assert d['uniform_schedule_only'] is True and d['theorem_threshold_is_actual_optimal_budget'] is False
    parent, gaussian = record.parent(), record.gaussian()
    maxima = [{'image_index': i, 'maximum_u_interval': list(map(str, maximum(row)))} for i, row in enumerate(gaussian['rows'])]
    assert d['source_maxima'] == maxima and len(maxima) == 576
    constants = d['target_exponent_intervals']
    assert set(constants) == set(p['targets'])
    for alpha, interval in constants.items():
        log_interval(F(alpha), interval)
    assert len(d['pairs']) == len(parent['pairs']) == 576
    for pair, old in zip(d['pairs'], parent['pairs'], strict=True):
        i, j = old['indices']
        M = max(F(maxima[i]['maximum_u_interval'][1]), F(maxima[j]['maximum_u_interval'][1]))
        assert pair == {'pair_index': old['pair_index'], 'indices': old['indices'], 'parent_DN_equal': old['parent_DN_equal'],
                        'distance_interval': old['accepted_raw_distance_bounds'], 'maximum_u_upper': str(M)}
    old_decisions = record.old_decisions()
    lines = iter(raw.decode().splitlines())
    assert next(lines) == 'row,role,gates,alpha,parent_status,status,parent_upper,affinity_upper,combined_upper,h_lower,h_upper'
    finite = improved = decision_count = 0
    thresholds, statuses, changes = Counter(), Counter(), Counter()
    assert len(d['exposures']) == len(parent['exposures']) == 2304
    for role, previous in zip(d['exposures'], parent['exposures'], strict=True):
        assert all(role[k] == previous[k] for k in ['exposure_role', 'pair_index', 'reference_exposure'])
        E = role['reference_exposure']
        pair = d['pairs'][role['pair_index']]
        q, EM = E*F(pair['distance_interval'][0]), E*F(pair['maximum_u_upper'])
        assert len(role['targets']) == len(previous['targets']) == 3
        for card, old in zip(role['targets'], previous['targets'], strict=True):
            assert all(card[k] == old[k] for k in ['alpha', 'accepted_raw_status'])
            before = old['sufficient']
            assert card['old_sufficient_status'] == before['status'] and card['old_sufficient_gate'] == before['gate_count']
            threshold(card['new_threshold'], q, EM, F(card['alpha']), constants[card['alpha']])
            n = card['new_threshold']['upper_gate']
            smaller = n is not None and before['gate_count'] is not None and n < before['gate_count']
            assert card['strictly_smaller_sufficient_count'] == smaller
            finite += n is not None
            improved += smaller
            thresholds[card['new_threshold']['status']] += 1
        for N in p['gate_counts']:
            for alpha in p['targets']:
                fields = next(lines).split(',')
                assert len(fields) == 11
                index, source, gates = map(int, fields[:3])
                old = old_decisions[decision_count]
                assert (index, source, gates, fields[3]) == (decision_count, role['exposure_role'], N, alpha)
                assert fields[4] == old['status'] and F(fields[6]) == F(old['upper_risk_bound'])
                lo, hi = check_h(EM/N, fields[9:11])
                bound = F(fields[7])
                assert 0 <= bound <= F(1, 2)
                assert record.arithmetic(secondary=True).exp_bound(q*lo/2)[1]/2 <= bound
                combined = min(bound, F(old['upper_risk_bound']))
                assert combined == F(fields[8])
                target = F(alpha)
                assert not old['exclusion_reasons'] or combined > target
                status = 'TARGET_IMPOSSIBLE' if old['exclusion_reasons'] else 'UNIFORM_SPLIT_CLASSIFIER_EXISTS' if combined <= target else 'UNRESOLVED'
                assert fields[5] == status
                statuses[status] += 1
                changes[old['status']+' -> '+status] += 1
                decision_count += 1
        assert time.monotonic()-began < p['phase_wall_seconds']
    assert next(lines, None) is None
    counts = {'images': 576, 'pixels': 589824, 'pairs': 576, 'parent_DN_equal_pairs': sum(c['parent_DN_equal'] for c in d['pairs']),
              'exposure_roles': 2304, 'threshold_roles': 6912, 'finite_theorem_thresholds': finite, 'strictly_smaller_sufficient_counts': improved,
              'grid_decisions': decision_count, 'threshold_statuses': dict(sorted(thresholds.items())),
              'decision_statuses': dict(sorted(statuses.items())), 'matched_status_changes': dict(sorted(changes.items()))}
    assert decision_count == 41472 and d['counts'] == counts
    tape = record.compress(raw)
    assert d['decisions'] == {'path': 'results/decisions.csv.gz', 'canonical_sha256': record.hashlib.sha256(raw).hexdigest(),
                              'gzip_sha256': record.hashlib.sha256(tape).hexdigest(), 'canonical_bytes': len(raw), 'gzip_bytes': len(tape)}
    return {'status': 'PASS', 'version': record.VERSION, 'study_sha256': record.digest(d), 'counts': counts,
            'integer_pixels_reconstructed': 589824, 'log_interval_endpoints_checked_by_exponentials': 6,
            'every_h_interval_threshold_and_grid_comparison_checked': True, 'primary_arithmetic_or_logseries_imported': False,
            'accepted_raw_and_necessary_proofs_reused': True, 'physical_validation': False, 'formal_proof_checker': False}

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    assert record.sha(record.HERE/'results/study.json') == args.study_sha256
    result = verify(record.load(record.HERE/'results/study.json'), record.tape(record.HERE/'results/decisions.csv.gz'), p)
    path = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(path, result)
    else:
        assert record.sha(path) == args.audit_sha256 and record.load(path) == result
    print(record.encoded(result).decode(), end='')
