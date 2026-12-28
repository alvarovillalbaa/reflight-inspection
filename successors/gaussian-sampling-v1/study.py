"""Equal-flux Gaussian information contrasts,without native detection or labels."""
import argparse
from fractions import Fraction as F
import hashlib
from itertools import product, combinations
import time
import gaussian
import record


def definitions(inputs, protocol):
    for length, phase, orientation, variance, scheme in product(inputs['lengths_exact'], inputs['phases_exact'], inputs['orientations'], protocol['base_variances'], protocol['schemes']):
        group = '|'.join([length, phase, orientation, variance, scheme])
        for pair in inputs['alias_width_contrast']:
            yield {'group': group, 'length': length, 'phase': phase, 'orientation': orientation, 'base_variance': variance,
                   'scheme': scheme, 'width': pair['width_exact'], 'contrast': pair['contrast_DN_exact']}


def run(protocol, pin):
    inputs = record.load(record.OWNER / protocol['parent_inputs']); size = inputs['size_pixels']
    rows, pairs = [], []; groups = {}; images = {}; began = time.monotonic()
    for index, d in enumerate(definitions(inputs, protocol)):
        w, length, phase, v = map(F, [d['width'], d['length'], d['phase'], d['base_variance']])
        contrast, background = int(d['contrast']), int(inputs['background_DN_exact']); center = F(inputs['center_exact'])
        transverse = v-w*w/12 if d['scheme'] == 'TRANSVERSE_VARIANCE_MATCHED' else v
        cross = gaussian.axis(center+phase-w/2, center+phase+w/2, transverse, size)
        along = gaussian.axis(center-length/2, center+length/2, v, size)
        wx, wy = (cross, along) if d['orientation'] == 'V' else (along, cross)
        gray, pixels, unresolved = gaussian.raster(wx, wy, contrast, background)
        flux = contrast*w*length; captured_lo = sum(background*gaussian.SCALE**2-b for a,b in gray); captured_hi = sum(background*gaussian.SCALE**2-a for a,b in gray)
        lost_lo, lost_hi = max(F(0), flux-F(captured_hi, gaussian.SCALE**2)), flux-F(captured_lo, gaussian.SCALE**2)
        if lost_hi < lost_lo:
            raise ValueError('finite field flux boundary')
        row = {'index': index, 'definition': d, 'transverse_variance': str(transverse), 'longitudinal_variance': str(v),
            'axes': {'x': wx, 'y': wy}, 'axis_bits': gaussian.BITS, 'axes_sha256': record.digest([wx, wy]),
            'quantized_uint8_sha256': hashlib.sha256(bytes(pixels)).hexdigest() if not unresolved else None,
            'unresolved_quantized_pixels': unresolved, 'infinite_plane_flux': str(flux),
            'cropped_flux_bounds': [str(F(captured_lo, gaussian.SCALE**2)), str(F(captured_hi, gaussian.SCALE**2))],
            'lost_flux_bounds': [str(lost_lo), str(lost_hi)],
            'ideal_transverse_variance_before_pixels': str(transverse+w*w/12),
            'ideal_transverse_fourth_cumulant_before_pixels': str(-w**4/120), 'moments_estimated_from_pixels': False}
        rows.append(row); groups.setdefault(d['group'], []).append(index); images[index] = (gray, pixels)
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('primary phase wall cap')
    for group, indices in groups.items():
        for a, b in combinations(indices, 2):
            distance, witness = gaussian.separation(images[a][0], images[b][0]); epsilon_rows = []
            for epsilon in protocol['error_budgets_DN']:
                threshold = 2*F(epsilon)*(1 << 40)
                status = 'DISJOINT' if distance[0] > threshold else 'OVERLAP' if distance[1] <= threshold else 'UNRESOLVED'
                epsilon_rows.append({'epsilon_DN': epsilon, 'status': status})
            known = not rows[a]['unresolved_quantized_pixels'] and not rows[b]['unresolved_quantized_pixels']
            pairs.append({'group': group, 'indices': [a,b], 'distance_bounds_units_2neg40_DN': distance, 'lower_witness_pixel_index': witness,
                'ideal_separation_certified': distance[0] > 0,
                'quantized_equal': images[a][1] == images[b][1] if known else None, 'bounded_error': epsilon_rows})
    if (len(rows),len(groups),len(pairs)) != (protocol['cases'],protocol['triples'],protocol['pair_comparisons']):
        raise ValueError('matrix denominator')
    summary = {'cases':len(rows),'triples':len(groups),'pair_comparisons':len(pairs),'ideal_separations_certified':sum(p['ideal_separation_certified'] for p in pairs),
        'quantized_equal_pairs':sum(p['quantized_equal'] is True for p in pairs),'quantized_distinct_pairs':sum(p['quantized_equal'] is False for p in pairs),
        'unresolved_quantized_pixels':sum(r['unresolved_quantized_pixels'] for r in rows),
        'bounded_error_counts':{epsilon:{s:sum(c['status']==s for p in pairs for c in p['bounded_error'] if c['epsilon_DN']==epsilon) for s in ['DISJOINT','OVERLAP','UNRESOLVED']} for epsilon in protocol['error_budgets_DN']},
        'new_measurements':0}
    return {'version':record.VERSION,'freeze_sha256':pin,'source_inputs_sha256':record.sha(record.OWNER/protocol['parent_inputs']),
            'rows':rows,'pairs':pairs,'summary':summary,'limits':protocol['limits']}


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256');a=p.parse_args()
    protocol=record.checked(a.freeze_sha256);path=record.STAGE/'results/study.json'
    if a.action=='replay' and (not a.study_sha256 or record.sha(path)!=a.study_sha256):raise ValueError('external study pin')
    result=run(protocol,a.freeze_sha256);data=record.encoded(result)
    if len(data)>protocol['maximum_report_bytes']:raise ValueError('report byte cap')
    if a.action=='capture':record.write(path,result)
    elif path.read_bytes()!=data:raise ValueError('exact first-study replay')
    print({'status':'PASS','study_sha256':record.sha(path),'summary':result['summary']})
