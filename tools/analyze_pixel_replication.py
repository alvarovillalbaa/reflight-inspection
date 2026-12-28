"""Reopen accepted digital-scale results, with complete CSV and no new fitting."""

import argparse
import csv
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'successors/pixel-replication-v1'
OUT = ROOT / 'docs/results/2026/11-18'
FREEZE = '5543bf59324a66c169fdc6263287ab7578dcfca0d57d122f6bdde00ab7ab5020'
sys.path.insert(0, str(STAGE))
from common import checked, encoded, load, sha


def analyze():
    settings = checked(FREEZE)
    report = load(STAGE / 'results/study.json'); audit = load(STAGE / 'results/independent.json')
    assert report['status'] == audit['status'] == 'PASS'
    assert report['freeze_sha256'] == audit['freeze_sha256'] == FREEZE
    assert audit['study_sha256'] == sha(STAGE / 'results/study.json')
    assert len(report['rows']) == audit['scheduled_rows_reconstructed'] == settings['scheduled_rows']
    matrix = []
    for row in report['rows']:
        value = {key: row[key] for key in ('case_id', 'campaign_id', 'lineage_id', 'factor', 'case_sha256', 'status')}
        value['metric_unavailable_reason'] = row.get('metric_unavailable_reason', row.get('reason'))
        value['derived_pgm_sha256'] = row.get('derived_pgm_sha256')
        for name in settings['algorithms']:
            algorithm = row.get('algorithms', {}).get(name, {})
            for field in ('score', 'regions', 'visual_flag', 'reference_geometry_sha256'):
                value[name + '_' + field] = algorithm.get(field)
        matrix.append(value)
    text = io.StringIO(newline=''); writer = csv.DictWriter(text, fieldnames=list(matrix[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(matrix)
    base = {r['case_id']: r for r in report['rows'] if r['factor'] == 1 and r['status'] == 'PASS'}
    changed = [r for r in report['rows'] if r['factor'] == 2 and r['status'] == 'PASS' and r['algorithms']['legacy_pixels']['visual_flag'] != base[r['case_id']]['algorithms']['legacy_pixels']['visual_flag']]
    residual = [r for r in report['rows'] if r['factor'] == 2 and 'pitch_length' in r.get('algorithms', {}) and r['algorithms']['pitch_length']['reference_geometry_sha256'] != base[r['case_id']]['algorithms']['pitch_length']['reference_geometry_sha256']]
    result = {'version': report['version'], 'status': 'PASS', 'counts': report['counts'], 'by_factor_algorithm': report['by_factor_algorithm'],
              'pins': {name: sha(STAGE / name) for name in ('freeze.json', 'results/study.json', 'results/independent.json')},
              'first_twofold_native_flag_change': {'source': base[changed[0]['case_id']], 'replica': changed[0]} if changed else None,
              'first_length_only_geometry_change': {'source': base[residual[0]['case_id']], 'replica': residual[0]} if residual else None,
              'interpretation': 'Same digital sampled field with no new optical information. Source-metric controls are unavailable in 26 cases; neither authenticated physical scale nor defect detection is established. No labels, threshold fitting or probability recalibration.',
              'independent_threshold_signs_unresolved': audit['unresolved_threshold_signs'],
              'new_optical_measurements': 0, 'new_untouched_holdout': False, 'physical_validation': False, 'operating_authority': 'none'}
    return result, matrix, text.getvalue().encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    result, matrix, table = analyze()
    for name, raw in [('pixel-replication-analysis.json', encoded(result)), ('pixel-replication-matrix.csv', table)]:
        path = OUT / name
        if args.check: assert path.read_bytes() == raw, path
        else:
            with path.open('xb') as handle: handle.write(raw)
    print({'status': result['status'], 'rows': len(matrix), 'pins': result['pins']})
