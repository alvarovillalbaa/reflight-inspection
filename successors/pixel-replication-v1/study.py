"""Complete, immutable digital replication study with unchanged source outcomes."""

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
from pathlib import Path

from common import HERE, ROOT, VERSION, admit, checked, digest, encoded, feature_record, load, metric_reason, serialize_pgm, sha, write
from kernel import components, replicate, scaled_features
from reflight_inspection.triage import image_features, predict


def seal():
    source = load(HERE / 'source-binding.json')
    from common import check_bindings
    check_bindings(ROOT, source['files_sha256'])
    files = sorted(p for p in HERE.rglob('*') if p.is_file() and 'results' not in p.relative_to(HERE).parts and '__pycache__' not in p.parts and p.name != 'freeze.json')
    write(HERE / 'freeze.json', {'version': VERSION, 'recorded_at': datetime.now(timezone.utc).isoformat(),
                               'files_sha256': {str(p.relative_to(HERE)): sha(p) for p in files}})


def calculate(settings):
    cases = load(ROOT / settings['source_cases']); model = load(ROOT / 'results/main-v2/model.json')
    original = {r['case_id']: r['prediction'] for r in load(ROOT / 'results/main-v2/ledger.json') if r['status'] == 'valid' and r['prediction']['arm'] == 'visual'}
    assert len(cases) == settings['case_count'] and len({c['case_id'] for c in cases}) == len(cases)
    rows = []; source_parities = []; threshold = model['thresholds']['visual']
    for case in cases:
        try: admitted = admit(case)
        except (ValueError, KeyError, TypeError) as error:
            for factor in settings['factors']:
                rows.append({'case_id': case['case_id'], 'campaign_id': case['campaign_id'], 'lineage_id': case['lineage_id'],
                             'factor': factor, 'case_sha256': digest(case), 'status': 'IDENTITY_OR_SOURCE_REFUSED', 'reason': str(error)})
            continue
        baseline_prediction = predict(admitted, model, 'visual')
        source_parities.append(baseline_prediction == original[case['case_id']])
        reason = metric_reason(case, settings['reference_pitch_m_per_pixel'])
        for factor in settings['factors']:
            row = {'case_id': case['case_id'], 'campaign_id': case['campaign_id'], 'lineage_id': case['lineage_id'],
                   'factor': factor, 'case_sha256': digest(case), 'status': 'PASS', 'metric_unavailable_reason': reason}
            try:
                pixels = replicate(admitted['pixels'], factor)
                pitch = F(case['image']['scale_m_per_pixel']) / factor if reason is None else None
                groups = components(pixels)
                row.update(width=pixels[0], height=pixels[1], derived_pgm_sha256=hashlib.sha256(serialize_pgm(pixels)).hexdigest(),
                           declared_pitch_m_exact=str(pitch) if pitch is not None else None,
                           subthree_reference_components=sum(g['count'] < 3 * factor ** 2 for g in groups),
                           algorithms={'legacy_pixels': feature_record(image_features(pixels), factor, pitch, threshold)})
                if reason is None:
                    for name, area in [('pitch_length', False), ('pitch_length_area', True)]:
                        value = scaled_features(groups, F(1, factor), area)
                        row['algorithms'][name] = feature_record(value, factor, pitch, threshold)
            except Exception as error:
                row.update(status='COMPUTATION_FAILED', error_type=type(error).__name__, error=str(error))
            rows.append(row)
    assert len(rows) == settings['scheduled_rows']
    by_case = {(r['case_id'], r['factor']): r for r in rows}
    controls = []
    for case in cases:
        base = by_case[case['case_id'], 1]
        if base['status'] != 'PASS': continue
        controls.append(base['algorithms']['legacy_pixels']['features_sha256'] == digest({'score': original[case['case_id']]['features']['visual'], 'regions': original[case['case_id']]['features']['regions']}))
        if base['metric_unavailable_reason'] is None:
            controls.append(len({value['features_sha256'] for value in base['algorithms'].values()}) == 1)
            for factor in settings['factors']:
                row = by_case[case['case_id'], factor]
                controls.append(row['status'] == 'PASS' and
                                row['algorithms']['pitch_length_area']['reference_geometry_sha256'] == base['algorithms']['legacy_pixels']['reference_geometry_sha256'] and
                                row['algorithms']['pitch_length_area']['image_plane_extents_exact_sha256'] == base['algorithms']['legacy_pixels']['image_plane_extents_exact_sha256'])
    aggregate = []
    for factor in settings['factors']:
        for algorithm in settings['algorithms']:
            members = [r for r in rows if r['factor'] == factor and r['status'] == 'PASS' and algorithm in r['algorithms']]
            deltas = [(r['algorithms'][algorithm], by_case[r['case_id'], 1]['algorithms'][algorithm]) for r in members]
            aggregate.append({'factor': factor, 'algorithm': algorithm, 'available_cases': len(members),
                              'visual_flags': sum(a['visual_flag'] for a, b in deltas),
                              'flag_changes': sum(a['visual_flag'] != b['visual_flag'] for a, b in deltas),
                              'new_flags': sum(a['visual_flag'] and not b['visual_flag'] for a, b in deltas),
                              'removed_flags': sum(b['visual_flag'] and not a['visual_flag'] for a, b in deltas),
                              'score_changes': sum(a['score'] != b['score'] for a, b in deltas),
                              'maximum_absolute_score_change': max((abs(a['score'] - b['score']) for a, b in deltas), default=0),
                              'reference_geometry_changes': sum(a['reference_geometry_sha256'] != b['reference_geometry_sha256'] for a, b in deltas)})
    failed = [r for r in rows if r['status'] == 'COMPUTATION_FAILED']
    return {'version': VERSION, 'status': 'PASS' if not failed and source_parities and all(source_parities) and controls and all(controls) else 'FAIL',
            'counts': {'scheduled_rows': len(rows), 'source_cases': len(cases), 'source_admitted_cases': len(source_parities),
                       'source_refused_cases': sum(r['factor'] == 1 and r['status'] == 'IDENTITY_OR_SOURCE_REFUSED' for r in rows),
                       'metric_available_cases': sum(r['factor'] == 1 and r['status'] == 'PASS' and r['metric_unavailable_reason'] is None for r in rows),
                       'computation_failures': len(failed), 'new_optical_measurements': 0},
            'source_visual_prediction_parities': len(source_parities), 'all_source_visual_predictions_unchanged': all(source_parities),
            'invariance_assertions': len(controls), 'all_invariance_assertions_pass': all(controls),
            'by_factor_algorithm': aggregate, 'rows': rows, 'labels_used_for_inference': False,
            'new_untouched_holdout': False, 'physical_validation': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('seal', 'capture', 'audit', 'replay', 'audit-replay'))
    parser.add_argument('--freeze-sha256'); parser.add_argument('--study-sha256'); parser.add_argument('--audit-sha256'); args = parser.parse_args()
    if args.mode == 'seal': seal(); print(sha(HERE / 'freeze.json')); return
    settings = checked(args.freeze_sha256)
    if args.mode in ('capture', 'replay'):
        if args.mode == 'capture': write(HERE / 'results/capture-attempt.json', {'version': VERSION, 'freeze_sha256': args.freeze_sha256, 'started_at': datetime.now(timezone.utc).isoformat()})
        elif sha(HERE / 'results/study.json') != args.study_sha256: raise ValueError('external study hash mismatch')
        result = calculate(settings); result['freeze_sha256'] = args.freeze_sha256
        target = HERE / 'results/study.json'
    else:
        if sha(HERE / 'results/study.json') != args.study_sha256: raise ValueError('external study hash mismatch')
        if args.mode == 'audit-replay' and sha(HERE / 'results/independent.json') != args.audit_sha256: raise ValueError('external audit hash mismatch')
        from audit import audit
        result = audit(settings, load(HERE / 'results/study.json'))
        result.update(freeze_sha256=args.freeze_sha256, study_sha256=args.study_sha256)
        target = HERE / 'results/independent.json'
    if args.mode in ('replay', 'audit-replay'):
        if target.read_bytes() != encoded(result): raise ValueError('exact replay mismatch')
    else: write(target, result)
    print({'mode': args.mode, 'status': result['status'], 'sha256': sha(target)})
    if result['status'] != 'PASS': raise SystemExit(1)


if __name__ == '__main__': main()
