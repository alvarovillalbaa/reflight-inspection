"""Strict immutable inputs and shared admission/serialization, not image analysis."""

from copy import deepcopy
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VERSION = 'ae07/pixel-replication/1.0.0'
sys.path.insert(0, str(ROOT / 'src'))
from reflight_inspection.evidence import encoded, read_pgm

spec = importlib.util.spec_from_file_location('_ae07_identity_source', ROOT / 'successors/identity-bound-v1/identity_bound.py')
identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)


def pairs(items):
    result = {}
    for key, value in items:
        if key in result: raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def load(path):
    def invalid(value): raise ValueError('nonfinite JSON: ' + value)
    return json.loads(Path(path).read_text(), object_pairs_hook=pairs, parse_constant=invalid)


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value): return hashlib.sha256(encoded(value)).hexdigest()


def write(path, value):
    raw = encoded(value)
    if len(raw) > load(HERE / 'protocol.json')['max_report_bytes']: raise ValueError('report byte cap')
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open('xb') as handle: handle.write(raw)


def check_bindings(base, bindings):
    base = Path(base).resolve()
    for name, expected in bindings.items():
        path = base / name
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.resolve().is_relative_to(base):
            raise ValueError('unconfined bound path')
        if sha(path) != expected: raise ValueError('changed bound file: ' + name)


def checked(expected):
    if sha(HERE / 'freeze.json') != expected: raise ValueError('external freeze hash mismatch')
    freeze = load(HERE / 'freeze.json')
    check_bindings(HERE, freeze['files_sha256'])
    source = load(HERE / 'source-binding.json')
    check_bindings(ROOT, source['files_sha256'])
    return load(HERE / 'protocol.json')


def admit(case): return identity.load_case(ROOT, deepcopy(case))


def metric_reason(case, reference):
    image = case.get('image') or {}
    if image.get('scale_m_per_pixel') is None: return 'missing_scale'
    if not image.get('calibration_ref'): return 'missing_calibration_reference'
    if image.get('configuration') != case['asset']['configuration']: return 'image_configuration_mismatch'
    value = image['scale_m_per_pixel']
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0: return 'invalid_scale'
    if F(value) != F(reference): return 'source_pitch_differs_from_reference'
    return None


def serialize_pgm(pixels):
    width, height, values = pixels
    return (f'P2\n{width} {height}\n255\n' + '\n'.join(' '.join(map(str, values[y * width:(y + 1) * width])) for y in range(height)) + '\n').encode()


def feature_record(features, factor, pitch, threshold):
    geometry = [{'box_reference_grid_exact': [str(F(x, factor)) for x in r['box_px']], 'score': r['score']} for r in features['regions']]
    extents = [str(max(r['box_px'][2] - r['box_px'][0], r['box_px'][3] - r['box_px'][1]) * pitch) for r in features['regions']] if pitch is not None else None
    return {'score': features['score'], 'visual_flag': features['score'] >= threshold,
            'regions': len(features['regions']), 'features_sha256': digest(features),
            'reference_geometry_sha256': digest(geometry),
            'image_plane_extents_exact_sha256': digest(extents) if extents is not None else None}
