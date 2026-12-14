"""Read frozen analytic-raster outcomes into reproducible postcapture tables."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]; OUT = OWNER/'docs/results/2026/11-19'; STAGE = OWNER/'successors/area-sampling-v1'
sys.path.insert(0, str(STAGE)); import records
FREEZE = 'ca0be28adcb9a82a62715995b3755d40501ac8179fe3357b64692a8fd147082b'
STUDY = 'd0e102e6fd5db8d43698749c094d8097a525601ffa500b214457d2814c488f38'
AUDIT = '4b14e3a41eba683e9a49cda7d93795365fce407c3803df3325fe30ecbd296c24'


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    records.checked(FREEZE); assert records.sha(STAGE/'results/study.json') == STUDY and records.sha(STAGE/'results/audit.json') == AUDIT
    study = records.load(STAGE/'results/study.json'); audit = records.load(STAGE/'results/audit.json')
    assert study['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == STUDY
    cases = []; groups = defaultdict(list)
    for raw in study['rows']:
        d, r = raw['definition'], raw['result']
        cases.append({'index': raw['index'], **d, 'native_score': r['diagnostic_features']['score'],
                      'native_visual_threshold_diagnostic': r['native_visual_threshold_diagnostic'],
                      'diagnostic_regions': len(r['diagnostic_features']['regions']),
                      **{k: r[k] for k in ('ideal_integrated_contrast_DN_area_exact', 'quantized_integrated_contrast_DN_area',
                                          'maximum_pixel_quantization_error_DN_exact', 'pgm_sha256', 'ideal_pixel_values_sha256')}})
        if d['cohort'] == 'phase_blur_matrix':
            key = tuple(d[k] for k in ('width_exact', 'length_exact', 'contrast_DN_exact', 'blur_exact', 'orientation'))
            groups[key].append(raw)
    phases = []
    for key, rows in groups.items():
        assert [r['definition']['phase_exact'] for r in rows] == ['0', '1/4', '1/2', '3/4']
        obj = dict(zip(('width_exact', 'length_exact', 'contrast_DN_exact', 'blur_exact', 'orientation'), key))
        for suffix, raw in zip(('0', '1over4', '1over2', '3over4'), rows, strict=True):
            obj['score_phase_'+suffix] = raw['result']['diagnostic_features']['score']
            obj['flag_phase_'+suffix] = raw['result']['native_visual_threshold_diagnostic']
        obj['distinct_scores'] = len({r['result']['diagnostic_features']['score'] for r in rows})
        obj['threshold_changes'] = len({r['result']['native_visual_threshold_diagnostic'] for r in rows}) > 1
        phases.append(obj)
    blur_summary = []
    for blur in records.load(STAGE/'inputs.json')['blur_widths_exact']:
        rows = [r for r in study['rows'] if r['definition']['cohort'] == 'phase_blur_matrix' and r['definition']['blur_exact'] == blur]
        selected = [r for r in phases if r['blur_exact'] == blur]
        blur_summary.append({'blur_exact': blur, 'cases': len(rows),
                             'native_visual_flags': sum(r['result']['native_visual_threshold_diagnostic'] for r in rows),
                             'phase_groups': len(selected), 'phase_groups_threshold_changes': sum(r['threshold_changes'] for r in selected),
                             'phase_groups_score_changes': sum(r['distinct_scores'] > 1 for r in selected)})
    aliases = []
    for a, c in zip(study['alias_groups'], study['known_contrast_groups'], strict=True):
        assert a['group'] == c['group']
        rows = [study['rows'][i] for i in a['indices']]; first = rows[0]; d, r = first['definition'], first['result']
        aliases.append({'group': a['group'], 'length_exact': d['length_exact'], 'blur_exact': d['blur_exact'], 'orientation': d['orientation'],
                        'widths_exact': ';'.join(x['definition']['width_exact'] for x in rows),
                        'contrasts_DN_exact': ';'.join(x['definition']['contrast_DN_exact'] for x in rows),
                        'width_contrast_product_exact': '30', 'maximum_width_ratio_exact': '4',
                        'alias_ideal_distinct': a['ideal_distinct_images'], 'alias_quantized_distinct': a['quantized_distinct_images'],
                        'known_contrast_ideal_distinct': c['ideal_distinct_images'], 'known_contrast_quantized_distinct': c['quantized_distinct_images'],
                        'native_score': r['diagnostic_features']['score'], 'native_visual_flag': r['native_visual_threshold_diagnostic'],
                        'ideal_integrated_contrast_DN_area_exact': r['ideal_integrated_contrast_DN_area_exact'], 'pgm_sha256': r['pgm_sha256']})
        assert {Q(x['definition']['width_exact'])*Q(x['definition']['contrast_DN_exact']) for x in rows} == {Q(30)}
        assert max(Q(x['definition']['width_exact']) for x in rows)/min(Q(x['definition']['width_exact']) for x in rows) == 4
    example = [r for r in study['rows'] if r['definition']['cohort'] == 'phase_blur_matrix' and
               all(r['definition'][k] == v for k, v in {'width_exact': '1/2', 'length_exact': '16', 'contrast_DN_exact': '64',
                   'blur_exact': '0', 'orientation': 'V'}.items()) and r['definition']['phase_exact'] in ('0', '1/2')]
    assert len(example) == 2 and [r['result']['native_visual_threshold_diagnostic'] for r in example] == [False, True]
    for raw in example:
        assert raw['result']['ideal_integrated_contrast_DN_area_exact'] == '512'
    tables = {'area-sampling-cases.csv': cases, 'area-sampling-phase-groups.csv': phases,
              'area-sampling-blur-summary.csv': blur_summary, 'area-sampling-alias-groups.csv': aliases}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    analysis = {'version': records.VERSION, 'status': 'PASS', 'pins': {'freeze.json': FREEZE, 'results/study.json': STUDY, 'results/audit.json': AUDIT},
                'analyzer_sha256': records.sha(Path(__file__)), 'study_counts': study['counts'], 'independent_counts': audit['counts'],
                'phase_groups': len(phases), 'phase_groups_with_threshold_changes': sum(r['threshold_changes'] for r in phases),
                'phase_groups_with_score_changes': sum(r['distinct_scores'] > 1 for r in phases), 'blur_summary': blur_summary,
                'main_visual_flags': sum(r['native_visual_flags'] for r in blur_summary),
                'maximum_pixel_quantization_error_DN_exact': str(max(Q(r['result']['maximum_pixel_quantization_error_DN_exact']) for r in study['rows'])),
                'maximum_absolute_quantized_total_deficit_error_DN_area_exact': str(max(abs(Q(r['result']['quantized_integrated_contrast_DN_area'])-Q(r['result']['ideal_integrated_contrast_DN_area_exact'])) for r in study['rows'])),
                'width_contrast_alias_pair_equalities': audit['counts']['exact_alias_pair_equalities'], 'alias_triples': len(aliases),
                'known_contrast_distinct_triples': audit['counts']['known_contrast_group_distinctions'], 'maximum_alias_width_ratio_exact': '4',
                'postcapture_phase_example': example,
                'CSV': {name: {'rows': len(tables[name]), 'sha256': hashlib.sha256(raw).hexdigest()} for name, raw in payloads.items()},
                'new_measurements': 0, 'new_untouched_empirical_holdout': False, 'physical_optical_transfer_or_scale_calibrated': False,
                'physical_detection_or_width_validated': False, 'native_packets_or_calibrated_probabilities_produced': False,
                'shared_written_imaging_and_native_score_semantics': True, 'formal_proof_assistant': False, 'operating_authority': 'none'}
    return analysis, tables, payloads


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    analysis, tables, payloads = analyze()
    if args.check:
        assert (OUT/'area-sampling-analysis.json').read_bytes() == records.encoded(analysis)
        for name, raw in payloads.items():
            assert (OUT/name).read_bytes() == raw, name
    else:
        records.write(OUT/'area-sampling-analysis.json', analysis)
        for name, raw in payloads.items():
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'cases': len(tables['area-sampling-cases.csv']), 'phase_groups_threshold_changes': analysis['phase_groups_with_threshold_changes'],
           'blur_summary': analysis['blur_summary'], 'quantized_total_deficit_max_error': analysis['maximum_absolute_quantized_total_deficit_error_DN_area_exact']})
