"""Complete matched gate-grid/resource summaries and immutable lineage."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as F
import io
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/gate-affinity-v1.0.2'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record

def pins():
    p = record.load(OUT/'gate-affinity-pins.json')
    assert set(p) == {'freeze.json', 'results/study.json', 'results/audit.json'}
    for n, h in p.items():
        assert record.sha(STAGE/n) == h
    record.checked(p['freeze.json'])
    return p

def analyze():
    scientific = pins()
    d = record.load(STAGE/'results/study.json')
    parent = record.parent()
    tables = {'images': [], 'pairs': [], 'exposures': [], 'thresholds': [], 'grid': []}
    for c in d['source_maxima']:
        tables['images'].append({'image': c['image_index'], 'maximum_u_lower': c['maximum_u_interval'][0], 'maximum_u_upper': c['maximum_u_interval'][1]})
    for c in d['pairs']:
        tables['pairs'].append({'pair': c['pair_index'], 'first_image': c['indices'][0], 'second_image': c['indices'][1],
                                'old_DN_equal': c['parent_DN_equal'], 'distance_lower': c['distance_interval'][0],
                                'distance_upper': c['distance_interval'][1], 'maximum_u_upper': c['maximum_u_upper']})
    ratios, finite = [], []
    for role, old in zip(d['exposures'], parent['exposures'], strict=True):
        pair = d['pairs'][role['pair_index']]
        tables['exposures'].append({'role': role['exposure_role'], 'pair': role['pair_index'], 'reference_exposure': role['reference_exposure'],
                                    'old_raw_risk_lower': old['accepted_raw_risk_bounds'][0], 'old_raw_risk_upper': old['accepted_raw_risk_bounds'][1],
                                    'distance_lower': pair['distance_interval'][0], 'maximum_u_upper': pair['maximum_u_upper']})
        for c in role['targets']:
            t = c['new_threshold']
            a, b = t['lower_gate'], t['upper_gate']
            before = c['old_sufficient_gate']
            ratio = None if before is None or b is None else F(before, b)
            if ratio is not None:
                ratios.append(ratio)
            if b is not None:
                finite.append({'role': role['exposure_role'], 'pair': role['pair_index'], 'E': role['reference_exposure'], 'alpha': c['alpha'],
                               'lower': a, 'upper': b, 'old': before})
            tables['thresholds'].append({'role': role['exposure_role'], 'pair': role['pair_index'], 'reference_exposure': role['reference_exposure'],
                                         'alpha': c['alpha'], 'accepted_raw_status': c['accepted_raw_status'], 'status': t['status'],
                                         'old_sufficient_gate': before, 'new_lower_gate': a, 'new_upper_gate': b,
                                         'theorem_integer_gap': None if a is None else b-a, 'old_to_new_sufficient_ratio': None if ratio is None else str(ratio),
                                         'strictly_smaller_sufficient_count': c['strictly_smaller_sufficient_count']})
    raw_decisions = record.tape(STAGE/'results/decisions.csv.gz')
    reader = csv.DictReader(io.StringIO(raw_decisions.decode()))
    grid = Counter()
    for row in reader:
        E = d['exposures'][int(row['role'])]['reference_exposure']
        grid[(E, int(row['gates']), row['alpha'], row['parent_status'], row['status'])] += 1
    tables['grid'] = [{'reference_exposure': E, 'gates': N, 'alpha': alpha, 'parent_status': before, 'status': after, 'pairs': count}
                      for (E, N, alpha, before, after), count in sorted(grid.items())]
    lineage = {'version': 'ae07/gate-affinity/lineage/1.0.2', 'scientific_pins': scientific, 'split_parent_pins': record.PINS,
               'accepted_original_freeze': record.ORIGINAL_PIN, 'integer_adapter_freeze': record.ADAPTER_PIN,
               'original_freeze_path': str((record.ORIGINAL/'freeze.json').relative_to(OWNER)),
               'integer_adapter_freeze_path': str((record.ADAPTER/'freeze.json').relative_to(OWNER)),
               'failed_captures': [{'path': n, 'sha256': record.sha(OWNER/n)} for n in [
                   'docs/results/2026/11-21/gate-affinity-first.json', 'docs/results/2026/11-21/gate-affinity-correction-first.json',
                   'docs/results/2026/11-21/gate-affinity-correction-api-refusal.json']],
               'parent_sources': parent['sources'], 'parent_decision_tape': {'path': str((record.PARENT/'results/decisions.json.gz').relative_to(OWNER)),
                                                                          'sha256': parent['decision_tape_sha256']},
               'new_decisions': d['decisions'], 'units': d['units']}
    raw = {}
    for name, rows in tables.items():
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        raw['gate-affinity-'+name+'.csv'] = stream.getvalue().encode()
    summary = {'status': 'PASS', 'scientific_pins': scientific, 'counts': d['counts'],
                'finite_thresholds': len(finite), 'adjacent_theorem_brackets': sum(c['upper']-c['lower'] == 1 for c in finite),
                'old_to_new_sufficient_ratio_bounds': [str(min(ratios)), str(max(ratios))] if ratios else None,
                'E1e8_alpha10percent_upper_gate_range': [min(c['upper'] for c in finite if c['E'] == 10**8 and c['alpha'] == '1/10'),
                                                       max(c['upper'] for c in finite if c['E'] == 10**8 and c['alpha'] == '1/10')],
                'exact_actual_optimal_gate_budget_claimed': False, 'physical_validation': False,
                'CSV_sha256': {n: record.hashlib.sha256(body).hexdigest() for n, body in raw.items()},
                'CSV_rows': {'gate-affinity-'+n+'.csv': len(rows) for n, rows in tables.items()},
                'CSV_cells': sum(len(rows)*len(rows[0]) for rows in tables.values()), 'lineage_sha256': record.digest(lineage)}
    return summary, raw, lineage

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    summary, payloads, lineage = analyze()
    for n, value in [('gate-affinity-analysis.json', summary), ('gate-affinity-lineage.json', lineage)]:
        if args.check:
            assert (OUT/n).read_bytes() == record.encoded(value)
        else:
            record.write(OUT/n, value)
    for n, raw in payloads.items():
        if args.check:
            assert (OUT/n).read_bytes() == raw
        else:
            with (OUT/n).open('xb') as f:
                f.write(raw)
    print(record.encoded({'status': 'PASS', 'counts': summary['counts'], 'CSV_rows': summary['CSV_rows'], 'CSV_cells': summary['CSV_cells']}).decode(), end='')
