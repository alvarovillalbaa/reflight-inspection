"""Specific full-report refusals and confined FND artifact readbacks."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]; OUT = OWNER/'docs/results/2026/11-19'; STAGE = OWNER/'successors/area-sampling-v1'
sys.path.insert(0, str(STAGE)); import records; import audit
from analyze_area_sampling import FREEZE, STUDY, AUDIT


def save_or_check(name, value, check):
    if check:
        assert (OUT/name).read_bytes() == records.encoded(value), name
    else:
        records.write(OUT/name, value)


def negative(check):
    protocol = records.checked(FREEZE); inputs = records.load(STAGE/'inputs.json')
    assert records.sha(STAGE/'results/study.json') == STUDY and records.sha(STAGE/'results/audit.json') == AUDIT
    report = records.load(STAGE/'results/study.json'); checks = []
    def variant(name, change):
        forged = deepcopy(report); change(forged)
        try:
            audit.verify(forged, protocol, inputs, FREEZE, STUDY)
        except ValueError as exc:
            checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError('forged complete report accepted: '+name)
    variant('case_removed', lambda r: r['rows'].pop())
    variant('source_binding_forged', lambda r: r.__setitem__('source_binding_sha256', '0'*64))
    variant('physical_width_validation_promoted', lambda r: r.__setitem__('physical_detection_or_width_validated', True))
    variant('geometry_changed', lambda r: r['rows'][0]['definition'].__setitem__('width_exact', '1/4'))
    variant('quantized_raster_digest_changed', lambda r: r['rows'][0]['result'].__setitem__('pgm_sha256', '0'*64))
    variant('ideal_raster_digest_changed', lambda r: r['rows'][0]['result'].__setitem__('ideal_pixel_values_sha256', '0'*64))
    variant('axis_integrals_digest_changed', lambda r: r['rows'][0]['result'].__setitem__('axis_integrals_sha256', '0'*64))
    variant('ideal_contrast_conservation_changed', lambda r: r['rows'][0]['result'].__setitem__('ideal_integrated_contrast_DN_area_exact', '999'))
    variant('pixel_quantization_error_changed', lambda r: r['rows'][0]['result'].__setitem__('maximum_pixel_quantization_error_DN_exact', '999'))
    variant('native_score_changed', lambda r: r['rows'][0]['result']['diagnostic_features'].__setitem__('score', 0.987654321))
    variant('native_threshold_sign_changed', lambda r: r['rows'][0]['result'].__setitem__('native_visual_threshold_diagnostic', not r['rows'][0]['result']['native_visual_threshold_diagnostic']))
    variant('alias_group_identity_changed', lambda r: r['alias_groups'][0]['indices'].__setitem__(0, 0))
    assert not {'kernel', 'design', 'study', 'reflight_inspection.triage'}.intersection(sys.modules)
    save_or_check('area-sampling-negative-reports.json', {'status': 'PASS', 'complete_report_tamper_rejections': len(checks),
                  'checks': checks, 'source_sha256': records.sha(Path(__file__)), 'primary_numerical_modules_imported': False,
                  'scope': 'Twelve specific complete-report mutations checked against independent integration/features and schedule/metadata;not exhaustive or formal.'}, check)
    print({'status': 'PASS', 'complete_report_tamper_rejections': len(checks)})


def contracts(check):
    records.checked(FREEZE); sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    envelopes = []; controls = []
    for role, path in [('freeze', STAGE/'freeze.json'), ('source-binding', STAGE/'source-binding.json'), ('inputs', STAGE/'inputs.json'),
                       ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'area-sampling-analysis.json')]:
        name = 'area-sampling-'+role+'.artifact.json'; created = records.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-07:area-sampling:1.0.0:'+role, 'artifact_type': 'AnalyticAreaSampling'+role.title(),
               'project_id': 'AE-07', 'producer_version': 'sha256:'+FREEZE, 'evidence_class': 'derived', 'payload_path': str(path.relative_to(OWNER)),
               'payload_sha256': records.sha(path), 'payload_schema': 'ae07/area-sampling-'+role+'/1.0.0',
               'units': {'geometry_and_box_PSF_width': 'pixel_pitch', 'linear_gray_and_contrast': 'DN', 'integrated_deficit': 'DN*pixel_pitch^2'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+STUDY, 'urn:sha256:'+AUDIT],
                              'parent_artifact_ids': [] if role == 'freeze' else ['AE-07:area-sampling:1.0.0:freeze']},
               'limitations': ['Authored continuous axis-aligned rectangles,separable normalized finite-support uniform-box PSF,linear gray,unit-area integration and nearest-DN ties-up quantization. Geometry is in pixel pitches with no physical scale.',
                               'Width/contrast product30 yields identical samples only in the constructed single-pixel-support family. The fourfold width ambiguity is not a universal real-camera resolution or global inverse theorem. Fixed contrast removes this particular equality only.',
                               'Phase and blur counts are diagnostic threshold crossings on the registered authored matrix,not physical detection quality,POD,sensitivity,confidence intervals or a calibrated population.',
                               'Native detector sees pixels only. No truth labels or geometry enter its feature extraction;diagnostic proposals are not emitted localized findings or physical crack-opening measurements. No packet or calibrated probability is produced.',
                               'Independent piecewise integration and union-find/exact binary64 scoring share the written imaging and native score semantics. No formal proof assistant,empirical optical/radiometric/noise calibration or untouched specimen holdout.',
                               'No old images,labels,splits,thresholds,packets or negative results are changed. FND checks structure and raw integrity,not physics. No new measurement,physical validation,source export,fresh installation,hardware or operating authority.']}
        assert not validate(obj, 'artifact', root=OWNER), validate(obj, 'artifact', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        save_or_check(name, obj, check); envelopes.append({'role': role, 'path': name, 'sha256': records.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            forged = deepcopy(obj); forged[key] = value; errors = validate(forged, 'artifact', root=OWNER)
            assert errors; controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    save_or_check('area-sampling-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls),
                  'checks': controls, 'FND_source_changed': False, 'physical_validation': False, 'operating_authority': 'none'}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('negative', 'contracts')); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    if args.mode == 'negative':
        negative(args.check)
    else:
        contracts(args.check)
