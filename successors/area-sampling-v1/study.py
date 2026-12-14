"""Exclusive complete analytic-raster capture and unchanged native score replay."""
import argparse
from collections import Counter
import time
import records
import design
import kernel


def run(inputs, protocol, freeze):
    threshold = records.load(records.OWNER/'results/main-v2/model.json')['thresholds']['visual']
    began = time.monotonic(); rows = []; errors = []
    for index, definition in enumerate(design.cases(inputs)):
        try:
            result = kernel.evaluate(definition, inputs, threshold)
            rows.append({'index': index, 'definition': definition, 'status': 'PASS', 'result': result})
        except ValueError as exc:
            row = {'index': index, 'definition': definition, 'status': 'RETAINED_FAILURE', 'reason': str(exc)}
            rows.append(row); errors.append(row)
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('300s primary phase cap')
    alias_groups = []; control_groups = []; transposes = {}
    for row in rows:
        if row['status'] != 'PASS':
            continue
        d = row['definition']; r = row['result']; key = tuple((k, v) for k, v in d.items() if k not in ('orientation', 'alias_group'))
        transposes.setdefault(key, {})[d['orientation']] = r
    for members in transposes.values():
        first, second = members['V'], members['H']
        if first['orientation_neutral_pgm_sha256'] != second['orientation_neutral_pgm_sha256'] or first['diagnostic_features']['score'] != second['diagnostic_features']['score'] or first['native_visual_threshold_diagnostic'] != second['native_visual_threshold_diagnostic']:
            raise ValueError('transpose raster/score/decision control')
    for cohort, out in [('width_contrast_alias', alias_groups), ('known_contrast_control', control_groups)]:
        names = sorted({r['definition']['alias_group'] for r in rows if r['definition']['cohort'] == cohort})
        for group in names:
            selected = [r for r in rows if r['definition']['cohort'] == cohort and r['definition']['alias_group'] == group]
            good = all(r['status'] == 'PASS' for r in selected)
            ideal = {r['result']['ideal_pixel_values_sha256'] for r in selected if r['status'] == 'PASS'}
            pixels = {r['result']['pgm_sha256'] for r in selected if r['status'] == 'PASS'}
            if not good or len(selected) != 3 or (len(ideal), len(pixels)) != ((1, 1) if cohort == 'width_contrast_alias' else (3, 3)):
                raise ValueError('registered alias/fixed-contrast control')
            if cohort == 'width_contrast_alias' and len({records.digest(r['result']['diagnostic_features']) for r in selected}) != 1:
                raise ValueError('identical raster diagnostic parity')
            out.append({'group': group, 'indices': [r['index'] for r in selected], 'ideal_distinct_images': len(ideal), 'quantized_distinct_images': len(pixels)})
    return {'version': records.VERSION, 'status': 'PASS' if not errors and len(rows) == 1548 else 'FAIL', 'freeze_sha256': freeze,
            'source_binding_sha256': records.sha(records.HERE/'source-binding.json'), 'native_visual_threshold': threshold,
            'rows': rows, 'errors': errors, 'alias_groups': alias_groups, 'known_contrast_groups': control_groups,
            'counts': {'cases': len(rows), 'cohorts': dict(Counter(r['definition']['cohort'] for r in rows)),
                       'alias_groups': len(alias_groups), 'known_contrast_groups': len(control_groups), 'transpose_pairs': len(transposes)},
            'native_images_labels_splits_or_thresholds_changed': False, 'labels_or_geometry_passed_to_native_features': False,
            'new_measurements': 0, 'new_untouched_empirical_holdout': False, 'stored_new_raster_files': 0,
            'physical_optical_transfer_or_scale_calibrated': False, 'physical_detection_or_width_validated': False,
            'native_packets_or_calibrated_probabilities_produced': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256'); args = parser.parse_args()
    protocol = records.checked(args.freeze_sha256); path = records.HERE/'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if args.mode == 'replay' and records.sha(path) != args.study_sha256:
        raise ValueError('external study mismatch')
    result = run(records.load(records.HERE/'inputs.json'), protocol, args.freeze_sha256); records.checked(args.freeze_sha256)
    if args.mode == 'capture':
        records.write(path, result)
    elif records.encoded(result) != path.read_bytes():
        raise ValueError('byte-exact study replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': records.sha(path)})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
