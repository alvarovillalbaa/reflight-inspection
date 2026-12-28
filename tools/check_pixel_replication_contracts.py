"""Existing FND envelope and raw-payload integrity; no inspection authority."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'successors/pixel-replication-v1'
OUT = ROOT / 'docs/results/2026/11-18'
sys.path.insert(0, str(STAGE))
from common import VERSION, checked, encoded, load, sha
sys.path.insert(0, str(ROOT.parent / 'research-contracts/src'))
from research_contracts import validate

FREEZE = '5543bf59324a66c169fdc6263287ab7578dcfca0d57d122f6bdde00ab7ab5020'


def main(check):
    checked(FREEZE)
    analysis = load(OUT / 'pixel-replication-analysis.json')
    assert analysis['status'] == 'PASS'
    payloads = {'freeze': STAGE / 'freeze.json', 'source-binding': STAGE / 'source-binding.json',
                'study': STAGE / 'results/study.json', 'audit': STAGE / 'results/independent.json', 'analysis': OUT / 'pixel-replication-analysis.json'}
    rejections = []
    for name, path in payloads.items():
        target = OUT / ('pixel-replication-' + name + '.artifact.json')
        if check: record = load(target)
        else:
            record = {'schema_version': '0.1.0', 'artifact_id': 'AE-07:pixel-replication:1.0.0:' + name,
                      'project_id': 'AE-07', 'artifact_type': 'PixelReplication' + name.title().replace('-', ''),
                      'producer_version': VERSION, 'payload_path': str(path.relative_to(ROOT)), 'payload_sha256': sha(path),
                      'payload_schema': 'ae07/pixel-replication-' + name + '/1.0.0', 'evidence_class': 'derived',
                      'units': {'image_plane_length': 'm', 'pixel_pitch': 'm/pixel', 'score': '1'},
                      'provenance': {'created_at': datetime.now(timezone.utc).isoformat(), 'producer_revision': 'sha256:' + FREEZE,
                                     'source_refs': ['urn:sha256:' + sha(STAGE / 'source-binding.json')], 'parent_artifact_ids': []},
                      'limitations': ['Lossless digital descendants of the same 256 exposed authored source images; no new optical information, physical specimen or untouched holdout.',
                                      'Metric controls are unavailable when scale/calibration/configuration admission fails. Source scale metadata are not authenticated metrology.',
                                      'No label enters feature extraction, threshold tuning or probability recalibration. Invariance is not detection, POD or physical crack-size qualification.',
                                      'Source identity admission, native PGM decoding, metric admission and JSON serialization are shared audit dependencies.',
                                      'FND verifies envelope semantics and raw-byte integrity only, not numerical acceptance, source authenticity or physical validity.',
                                      'No maintenance/flight authority, source export, fresh installation, infrastructure or publication.']}
            errors = validate(record, 'artifact', root=ROOT)
            if errors: raise AssertionError(errors)
            with target.open('xb') as handle: handle.write(encoded(record))
        errors = validate(record, 'artifact', root=ROOT)
        if errors: raise AssertionError(errors)
        assert record['payload_sha256'] == sha(path) and record['producer_version'] == VERSION
        for field, value in [('payload_sha256', '0' * 64), ('payload_path', '../escape.json'), ('producer_version', 'main')]:
            tampered = deepcopy(record); tampered[field] = value
            errors = validate(tampered, 'artifact', root=ROOT)
            assert errors, (name, field)
            rejections.append({'artifact': name, 'field': field, 'codes': sorted({e['code'] for e in errors})})
    result = {'status': 'PASS', 'envelopes': len(payloads), 'tamper_rejections': len(rejections), 'checks': rejections,
              'scope': 'FND-01 schema/semantics and raw integrity only', 'physical_validation': False, 'fresh_installation': False}
    target = OUT / 'pixel-replication-fnd.json'
    if check: assert target.read_bytes() == encoded(result)
    else:
        with target.open('xb') as handle: handle.write(encoded(result))
    print({key: result[key] for key in ('status', 'envelopes', 'tamper_rejections')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); main(parser.parse_args().check)
