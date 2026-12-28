"""Separate inverse-index transform, union-find geometry and rational score audit."""

from fractions import Fraction as F
import hashlib

from common import ROOT, VERSION, admit, digest, load, metric_reason


def indexed_replication(pixels, factor):
    width, height, source = pixels
    w, h = width * factor, height * factor
    return w, h, [source[(y // factor) * width + x // factor] for y in range(h) for x in range(w)]


def union_groups(pixels):
    width, height, values = pixels
    histogram = [0] * 256
    for value in values: histogram[value] += 1
    def order(rank):
        count = 0
        for value, number in enumerate(histogram):
            count += number
            if count > rank: return value
        raise AssertionError('empty histogram')
    background = F(order((len(values) - 1) // 2) + order(len(values) // 2), 2)
    parents = [-1] * len(values)
    def find(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]; i = parents[i]
        return i
    for i, value in enumerate(values):
        if background - value < 24: continue
        parents[i] = i
        if i % width and parents[i - 1] >= 0: parents[find(i)] = find(i - 1)
        if i >= width and parents[i - width] >= 0: parents[find(i)] = find(i - width)
    groups = {}
    for i, value in enumerate(values):
        if parents[i] < 0: continue
        group = groups.setdefault(find(i), {'xs': [], 'ys': [], 'count': 0, 'sum': F(0)})
        group['xs'].append(i % width); group['ys'].append(i // width)
        group['count'] += 1; group['sum'] += background - value
    return [{'box': [min(g['xs']), min(g['ys']), max(g['xs']) + 1, max(g['ys']) + 1],
             'count': g['count'], 'contrast_exact': g['sum'] / g['count']} for g in groups.values()]


def reference_features(groups, factor, algorithm, threshold, tolerance, guard):
    pitch = F(1) if algorithm == 'legacy_pixels' else F(1, factor)
    normalized_area = algorithm == 'pitch_length_area'
    regions = []; exact_scores = []; arithmetic = 0
    for group in groups:
        area = group['count'] * pitch ** 2 if normalized_area else F(group['count'])
        if area < 3: continue
        box = group['box']; extent = max(box[2] - box[0], box[3] - box[1])
        exact = min(F(1), extent * pitch * group['contrast_exact'] / 1440)
        value = round(min(1.0, float(extent * pitch) / 18 * float(group['contrast_exact']) / 80), 10)
        assert abs(F(value) - exact) <= tolerance
        arithmetic += 1; exact_scores.append(exact); regions.append({'box_px': box, 'score': value})
    regions.sort(key=lambda region: (-region['score'], region['box_px']))
    score = max((r['score'] for r in regions), default=0.0); exact_max = max(exact_scores, default=F(0))
    resolved = abs(exact_max - F(threshold)) > guard
    if resolved: assert (score >= threshold) == (exact_max >= F(threshold))
    return {'score': score, 'regions': regions}, arithmetic, resolved


def reference_record(features, factor, pitch, threshold):
    geometry = []; extents = []
    for region in features['regions']:
        box = region['box_px']
        geometry.append({'box_reference_grid_exact': [str(F(coordinate) / factor) for coordinate in box], 'score': region['score']})
        if pitch is not None: extents.append(str(max(box[2] - box[0], box[3] - box[1]) * pitch))
    return {'score': features['score'], 'visual_flag': features['score'] >= threshold, 'regions': len(features['regions']),
            'features_sha256': digest(features), 'reference_geometry_sha256': digest(geometry),
            'image_plane_extents_exact_sha256': digest(extents) if pitch is not None else None}


def audit(settings, report):
    assert report['status'] == 'PASS' and report['version'] == VERSION
    cases = load(ROOT / settings['source_cases']); threshold = load(ROOT / 'results/main-v2/model.json')['thresholds']['visual']
    assert len(cases) == settings['case_count'] and len(report['rows']) == settings['scheduled_rows']
    tolerance = F(settings['audit_score_absolute_tolerance']); guard = F(settings['audit_decision_guard'])
    segmentations = pixels_checked = score_controls = resolved = unresolved = admitted_count = metric_count = refused = 0
    index = 0
    for case in cases:
        error = None
        try: evidence = admit(case)
        except (ValueError, KeyError, TypeError) as denied: error = str(denied)
        if error is None:
            admitted_count += 1; reason = metric_reason(case, settings['reference_pitch_m_per_pixel']); metric_count += reason is None
        else: refused += 1
        for factor in settings['factors']:
            row = report['rows'][index]; index += 1
            for key in ('case_id', 'campaign_id', 'lineage_id'): assert row[key] == case[key]
            assert row['factor'] == factor and row['case_sha256'] == digest(case)
            if error is not None:
                assert row['status'] == 'IDENTITY_OR_SOURCE_REFUSED' and row['reason'] == error
                assert 'algorithms' not in row
                continue
            assert row['status'] == 'PASS' and row['metric_unavailable_reason'] == reason
            pixels = indexed_replication(evidence['pixels'], factor); w, h, values = pixels
            raw = (f'P2\n{w} {h}\n255\n' + '\n'.join(' '.join(str(values[y * w + x]) for x in range(w)) for y in range(h)) + '\n').encode()
            assert row['derived_pgm_sha256'] == hashlib.sha256(raw).hexdigest() and row['width'] == w and row['height'] == h
            groups = union_groups(pixels); segmentations += 1; pixels_checked += len(values)
            pitch = F(case['image']['scale_m_per_pixel']) / factor if reason is None else None
            assert row['declared_pitch_m_exact'] == (str(pitch) if pitch is not None else None)
            assert row['subthree_reference_components'] == sum(g['count'] < 3 * factor ** 2 for g in groups)
            names = settings['algorithms'] if reason is None else ['legacy_pixels']
            assert list(row['algorithms']) == sorted(names)  # canonical JSON key order
            for name in names:
                features, controls, decision = reference_features(groups, factor, name, threshold, tolerance, guard)
                assert row['algorithms'][name] == reference_record(features, factor, pitch, threshold)
                score_controls += controls; resolved += decision; unresolved += not decision
    assert report['counts'] == {'scheduled_rows': index, 'source_cases': len(cases), 'source_admitted_cases': admitted_count,
                                'source_refused_cases': refused, 'metric_available_cases': metric_count,
                                'computation_failures': 0, 'new_optical_measurements': 0}
    base = {r['case_id']: r for r in report['rows'] if r['factor'] == 1}
    aggregate_checks = invariants = 0
    for actual in report['by_factor_algorithm']:
        factor, name = actual['factor'], actual['algorithm']
        members = [r for r in report['rows'] if r['factor'] == factor and r['status'] == 'PASS' and name in r['algorithms']]
        pairs = [(r['algorithms'][name], base[r['case_id']]['algorithms'][name]) for r in members]
        expected = {'factor': factor, 'algorithm': name, 'available_cases': len(pairs),
                    'visual_flags': sum(a['visual_flag'] for a, b in pairs), 'flag_changes': sum(a['visual_flag'] != b['visual_flag'] for a, b in pairs),
                    'new_flags': sum(a['visual_flag'] and not b['visual_flag'] for a, b in pairs), 'removed_flags': sum(b['visual_flag'] and not a['visual_flag'] for a, b in pairs),
                    'score_changes': sum(a['score'] != b['score'] for a, b in pairs),
                    'maximum_absolute_score_change': max([abs(a['score'] - b['score']) for a, b in pairs] or [0]),
                    'reference_geometry_changes': sum(a['reference_geometry_sha256'] != b['reference_geometry_sha256'] for a, b in pairs)}
        assert actual == expected; aggregate_checks += len(expected)
        if name == 'pitch_length_area':
            for a, b in pairs:
                assert a['reference_geometry_sha256'] == b['reference_geometry_sha256'] and a['image_plane_extents_exact_sha256'] == b['image_plane_extents_exact_sha256']; invariants += 1
    return {'version': VERSION, 'status': 'PASS', 'scheduled_rows_reconstructed': index,
            'source_admitted_cases': admitted_count, 'source_refused_cases': refused, 'metric_available_cases': metric_count,
            'separate_union_find_segmentations': segmentations, 'derived_pixels_rebuilt': pixels_checked,
            'rational_component_score_controls': score_controls, 'separate_threshold_sign_checks': resolved,
            'unresolved_threshold_signs': unresolved, 'aggregate_fields_reconstructed': aggregate_checks,
            'metric_geometry_invariance_checks': invariants, 'imports_primary_image_kernel': False,
            'shared_dependencies': ['identity-bound admission and native PGM decoding', 'metric-admission predicate', 'strict JSON and canonical byte encoding', 'written geometry/score definitions'],
            'physical_validation': False, 'operating_authority': 'none'}
