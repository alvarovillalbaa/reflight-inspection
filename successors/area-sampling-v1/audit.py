"""Independent piecewise integration, union-find and exact binary64 score audit."""
import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
import hashlib
from itertools import product
import sys
import time
import records


def need(value, reason):
    if not value:
        raise ValueError(reason)


def schedule(inputs):
    rows = []
    for values in product(*(inputs[k] for k in ('widths_exact', 'lengths_exact', 'contrasts_DN_exact', 'blur_widths_exact', 'phases_exact', 'orientations'))):
        rows.append(dict(zip(('width_exact', 'length_exact', 'contrast_DN_exact', 'blur_exact', 'phase_exact', 'orientation'), values), cohort='phase_blur_matrix', alias_group=None))
    for cohort in ('width_contrast_alias', 'known_contrast_control'):
        for length, blur, orientation in product(inputs['lengths_exact'], inputs['alias_blur_widths_exact'], inputs['orientations']):
            for entry in inputs['alias_width_contrast']:
                rows.append({'cohort': cohort, 'width_exact': entry['width_exact'], 'length_exact': length,
                             'contrast_DN_exact': entry['contrast_DN_exact'] if cohort == 'width_contrast_alias' else inputs['fixed_contrast_DN_exact'],
                             'blur_exact': blur, 'phase_exact': '1/2', 'orientation': orientation, 'alias_group': length+'-'+blur+'-'+orientation})
    return rows


@lru_cache(maxsize=2048)
def weights(a, b, blur, size):
    if blur == 0:
        return tuple(max(Q(0), min(Q(i+1), b)-max(Q(i), a)) for i in range(size))
    values = []
    def profile(x):
        return max(Q(0), min(b, x+blur/2)-max(a, x-blur/2))/blur
    for i in range(size):
        points = sorted({Q(i), Q(i+1), *(v for v in (a-blur/2, a+blur/2, b-blur/2, b+blur/2) if i < v < i+1)})
        values.append(sum((profile(u)+profile(v))*(v-u)/2 for u, v in zip(points, points[1:])))
    need(min(values) >= 0 and max(values) <= 1 and sum(values) == b-a, 'independent area conservation')
    return tuple(values)


def nearest_even(q):
    q = Q(q); n, remainder = divmod(q.numerator, q.denominator)
    return n+int(2*remainder > q.denominator or 2*remainder == q.denominator and n % 2 != 0)


def binary64(q):
    q = Q(q)
    if not q:
        return Q(0)
    sign = 1 if q > 0 else -1; q = abs(q)
    exponent = q.numerator.bit_length()-q.denominator.bit_length()
    if q < Q(2)**exponent:
        exponent -= 1
    need(-100 < exponent < 100, 'registered normal-score binary64 domain')
    unit = Q(2)**(exponent-52)
    return sign*nearest_even(q/unit)*unit


def features(size, pixels, counts):
    ordered = sorted(pixels); n = len(ordered); bg = Q(ordered[n//2-1]+ordered[n//2], 2)
    dark = {i for i, p in enumerate(pixels) if bg-p >= 24}; parents = {i: i for i in dark}
    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]; i = parents[i]
        return i
    for i in sorted(dark):
        for j in (i-1 if i % size else -1, i-size):
            if j in dark:
                a, b = root(i), root(j); parents[max(a, b)] = min(a, b)
    groups = {}
    for i in dark:
        groups.setdefault(root(i), []).append(i)
    regions = []
    for members in groups.values():
        if len(members) < 3:
            continue
        xs, ys = [i % size for i in members], [i//size for i in members]
        box = [min(xs), min(ys), max(xs)+1, max(ys)+1]; extent = max(box[2]-box[0], box[3]-box[1])
        contrast = binary64(sum((bg-pixels[i] for i in members), Q(0))/len(members))
        score = binary64(binary64(Q(extent, 18))*contrast); score = min(Q(1), binary64(score/80))
        display = Q(nearest_even(score*10**10), 10**10); value = binary64(display)
        regions.append({'box_px': box, 'score': float(value)}); counts['binary64_roundings'] += 5; counts['candidate_scores'] += 1
    regions.sort(key=lambda r: (-r['score'], r['box_px']))
    return {'score': max((r['score'] for r in regions), default=0.0), 'regions': regions}


def pgm(size, pixels):
    return ('P2\n'+str(size)+' '+str(size)+'\n255\n'+' '.join(map(str, pixels))+'\n').encode()


def evaluate(d, inputs, threshold, counts):
    size = inputs['size_pixels']; center = Q(inputs['center_exact']); bg = Q(inputs['background_DN_exact'])
    w, length, contrast, blur, phase = (Q(d[k]) for k in ('width_exact', 'length_exact', 'contrast_DN_exact', 'blur_exact', 'phase_exact'))
    cross = weights(center+phase-w/2, center+phase+w/2, blur, size); along = weights(center-length/2, center+length/2, blur, size)
    wx, wy = (cross, along) if d['orientation'] == 'V' else (along, cross)
    ideal = [bg-contrast*x*y for y in wy for x in wx]; pixels = []
    for value in ideal:
        integer, remainder = divmod(value.numerator, value.denominator)
        pixels.append(integer+int(2*remainder >= value.denominator))
    error = max(abs(Q(p)-v) for p, v in zip(pixels, ideal))
    need(sum(bg-v for v in ideal) == w*length*contrast and error <= Q(1, 2), 'independent deficit/quantization gate')
    native = features(size, pixels, counts)
    neutral = pixels if d['orientation'] == 'V' else [pixels[x*size+y] for y in range(size) for x in range(size)]
    result = {'pgm_sha256': hashlib.sha256(pgm(size, pixels)).hexdigest(), 'ideal_pixel_values_sha256': records.digest(list(map(str, ideal))),
              'axis_integrals_sha256': records.digest([list(map(str, wx)), list(map(str, wy))]),
              'orientation_neutral_pgm_sha256': hashlib.sha256(pgm(size, neutral)).hexdigest(),
              'ideal_integrated_contrast_DN_area_exact': str(w*length*contrast), 'quantized_integrated_contrast_DN_area': sum(int(bg)-v for v in pixels),
              'maximum_pixel_quantization_error_DN_exact': str(error), 'diagnostic_features': native,
              'native_visual_threshold_diagnostic': Q(native['score']) >= Q(threshold)}
    counts['axis_integrals'] += 2*size; counts['ideal_and_quantized_pixel_pairs'] += size*size
    counts['exact_integrated_contrast_controls'] += 1
    return result, tuple(ideal), tuple(pixels)


def verify(report, protocol, inputs, freeze, study_sha):
    began = time.monotonic(); threshold = records.load(records.OWNER/'results/main-v2/model.json')['thresholds']['visual']
    expected = {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': freeze, 'source_binding_sha256': records.sha(records.HERE/'source-binding.json'),
                'native_visual_threshold': threshold, 'errors': [], 'native_images_labels_splits_or_thresholds_changed': False,
                'labels_or_geometry_passed_to_native_features': False, 'new_measurements': 0, 'new_untouched_empirical_holdout': False,
                'stored_new_raster_files': 0, 'physical_optical_transfer_or_scale_calibrated': False,
                'physical_detection_or_width_validated': False, 'native_packets_or_calibrated_probabilities_produced': False, 'operating_authority': 'none'}
    need(set(report) == set(expected)|{'rows', 'alias_groups', 'known_contrast_groups', 'counts'}, 'complete report fields')
    for key, value in expected.items():
        need(type(report[key]) is type(value) and report[key] == value, 'report metadata: '+key)
    definitions = schedule(inputs); need(len(report['rows']) == len(definitions) == protocol['cases'] == 1548, 'complete raster schedule')
    groups = {}
    for cohort, field in [('width_contrast_alias', 'alias_groups'), ('known_contrast_control', 'known_contrast_groups')]:
        names = sorted({d['alias_group'] for d in definitions if d['cohort'] == cohort})
        groups[cohort] = [{'group': group, 'indices': [i for i, d in enumerate(definitions) if d['cohort'] == cohort and d['alias_group'] == group],
                           'ideal_distinct_images': 1 if cohort == 'width_contrast_alias' else 3,
                           'quantized_distinct_images': 1 if cohort == 'width_contrast_alias' else 3} for group in names]
        need(report[field] == groups[cohort], 'registered alias/control group metadata')
    counts = Counter(); stored_alias = {}; stored_control = {}; transposes = {}
    for index, (row, d) in enumerate(zip(report['rows'], definitions, strict=True)):
        need(set(row) == {'index', 'definition', 'status', 'result'} and row['index'] == index and row['definition'] == d and row['status'] == 'PASS', 'raster identity/status')
        result, ideal, pixels = evaluate(d, inputs, threshold, counts)
        need(row['result'] == result, 'complete raster/feature exact reconstruction')
        key = tuple((k, v) for k, v in sorted(d.items()) if k not in ('orientation', 'alias_group'))
        transposes.setdefault(key, {})[d['orientation']] = result
        if d['cohort'] == 'width_contrast_alias':
            group = d['alias_group']
            if group in stored_alias:
                need(stored_alias[group] == (ideal, pixels), 'literal ideal/quantized sample equality')
                counts['exact_alias_pair_equalities'] += 1
            else:
                stored_alias[group] = ideal, pixels
        if d['cohort'] == 'known_contrast_control':
            stored_control.setdefault(d['alias_group'], []).append((ideal, pixels))
        counts['cases'] += 1
        need(time.monotonic()-began <= protocol['phase_wall_seconds'], '300s independent cap')
    for members in stored_control.values():
        need(len(set(x[0] for x in members)) == len(set(x[1] for x in members)) == 3, 'known-contrast image distinction')
        counts['known_contrast_group_distinctions'] += 1
    for pair in transposes.values():
        need(pair['V']['orientation_neutral_pgm_sha256'] == pair['H']['orientation_neutral_pgm_sha256'], 'transpose raster control')
        need(pair['V']['diagnostic_features']['score'] == pair['H']['diagnostic_features']['score'] and pair['V']['native_visual_threshold_diagnostic'] == pair['H']['native_visual_threshold_diagnostic'], 'transpose score and threshold')
        counts['transpose_controls'] += 1
    need(report['counts'] == {'cases': 1548, 'cohorts': dict(Counter(d['cohort'] for d in definitions)), 'alias_groups': 18,
                              'known_contrast_groups': 18, 'transpose_pairs': 774}, 'complete summary counts')
    return {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': freeze, 'study_sha256': study_sha, 'counts': dict(counts),
            'primary_rendering_design_or_native_detector_imported': False, 'shared_written_imaging_and_native_score_semantics': True,
            'exact_binary64_and_decimal_rounding_reconstructed': True, 'formal_proof_assistant': False,
            'physical_detection_or_width_validated': False, 'physical_validation': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256', required=True); parser.add_argument('--audit-sha256')
    args = parser.parse_args(); protocol = records.checked(args.freeze_sha256); study = records.HERE/'results/study.json'; target = records.HERE/'results/audit.json'
    need(records.sha(study) == args.study_sha256, 'external study pin'); need(args.mode != 'capture' or not target.exists(), 'preserve first audit')
    if args.mode == 'replay':
        need(records.sha(target) == args.audit_sha256, 'external audit pin')
    result = verify(records.load(study), protocol, records.load(records.HERE/'inputs.json'), args.freeze_sha256, args.study_sha256)
    need(not {'kernel', 'design', 'study', 'reflight_inspection.triage'}.intersection(sys.modules), 'primary numerical imports')
    if args.mode == 'capture':
        records.write(target, result)
    else:
        need(records.encoded(result) == target.read_bytes(), 'byte-exact audit replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': records.sha(target)})


if __name__ == '__main__':
    main()
