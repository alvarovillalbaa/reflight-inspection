"""Whole-record scientific refusals and source-bound gate-affinity interchange."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/gate-affinity-v1.0.2'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import record
import audit
from analyze_gate_affinity import pins, analyze

def refused(label, call):
    try:
        call()
    except (AssertionError, ValueError, KeyError, IndexError, TypeError, StopIteration) as e:
        return {'case': label, 'rejected': True, 'structured_errors': [{'code': 'Gate_affinity_certificate_refused', 'message': str(e)}]}
    raise AssertionError('forgery admitted:'+label)

def finite(d):
    return next(c for r in d['exposures'] for c in r['targets'] if c['new_threshold']['upper_gate'] is not None)

def negative(check=False):
    scientific = pins()
    p = record.checked(scientific['freeze.json'])
    d = record.load(STAGE/'results/study.json')
    raw = record.tape(STAGE/'results/decisions.csv.gz')
    assert audit.verify(d, raw, p) == record.load(STAGE/'results/audit.json')
    checks = []
    mutations = [
        ('wrong-status', lambda x: x.update(status='QUALIFIED')),
        ('wrong-version', lambda x: x.update(version='main')),
        ('physical-sensor-promotion', lambda x: x['limits'].update(physical_sensor_calibrated=True)),
        ('physical-time-promotion', lambda x: x['limits'].update(physical_time_frame_rate_or_feasibility_established=True)),
        ('native-detector-promotion', lambda x: x['limits'].update(native_classifier_or_packet_evaluated=True)),
        ('optimal-actual-budget-promotion', lambda x: x.update(theorem_threshold_is_actual_optimal_budget=True)),
        ('adaptive-schedule-promotion', lambda x: x.update(uniform_schedule_only=False)),
        ('missing-image', lambda x: x['source_maxima'].pop()),
        ('understated-source-intensity', lambda x: x['source_maxima'][0].update(maximum_u_interval=['0', '0'])),
        ('forged-parent-distance', lambda x: x['pairs'][0].update(distance_interval=['0', '0'])),
        ('forged-target-log', lambda x: x['target_exponent_intervals'].update({'1/10': ['1', '1']})),
        ('missing-exposure-role', lambda x: x['exposures'].pop()),
        ('understated-sufficient-count', lambda x: finite(x)['new_threshold'].update(upper_gate=1)),
        ('overstated-contraction', lambda x: finite(x)['new_threshold'].update(upper_contraction=['1', '1'])),
        ('missing-theorem-lower-witness', lambda x: finite(x)['new_threshold'].update(lower_gate=1, lower_contraction=None)),
        ('forged-old-count-comparison', lambda x: finite(x).update(old_sufficient_gate=1)),
        ('false-DN-alias', lambda x: x['pairs'][0].update(parent_DN_equal=not x['pairs'][0]['parent_DN_equal'])),
        ('missing-target-card', lambda x: x['exposures'][0]['targets'].pop())]
    for label, mutate in mutations:
        print('checking '+label, flush=True)
        fake = copy.deepcopy(d)
        mutate(fake)
        checks.append(refused(label, lambda: audit.verify(fake, raw, p)))
    fake = copy.deepcopy(d)
    lines = raw.decode().splitlines()
    first = lines[1].split(',')
    first[5], first[7], first[8] = 'UNIFORM_SPLIT_CLASSIFIER_EXISTS', '0', '0'
    lines[1] = ','.join(first)
    corrupted = ('\n'.join(lines)+'\n').encode()
    tape = record.compress(corrupted)
    fake['decisions'].update(canonical_sha256=record.hashlib.sha256(corrupted).hexdigest(), gzip_sha256=record.sha(STAGE/'results/decisions.csv.gz'),
                             canonical_bytes=len(corrupted), gzip_bytes=len(tape))
    fake['decisions']['gzip_sha256'] = record.hashlib.sha256(tape).hexdigest()
    checks.append(refused('coherently-rehashed-zero-risk-grid', lambda: audit.verify(fake, corrupted, p)))
    result = {'status': 'PASS', 'positive_complete_audit': True, 'complete_report_refusals': len(checks), 'checks': checks,
              'checker_sha256': record.sha(Path(__file__)), 'study_sha256': scientific['results/study.json'], 'audit_sha256': scientific['results/audit.json']}
    path = OUT/'gate-affinity-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded({'status': 'PASS', 'complete_report_refusals': len(checks)}).decode(), end='')

def graph(cat):
    _, _, expected = analyze()
    assert cat == expected
    for path, pin in [(record.ORIGINAL/'freeze.json', cat['accepted_original_freeze']), (record.ADAPTER/'freeze.json', cat['integer_adapter_freeze'])]:
        assert record.sha(path) == pin
    for n, h in cat['split_parent_pins'].items():
        assert record.sha(record.PARENT/n) == h
    for source in cat['parent_sources'].values():
        assert record.sha(OWNER/source['path']) == source['sha256']
    for item in cat['failed_captures']:
        assert record.sha(OWNER/item['path']) == item['sha256']
        assert record.load(OWNER/item['path'])['status'] == 'FAIL'
    assert record.sha(OWNER/cat['parent_decision_tape']['path']) == cat['parent_decision_tape']['sha256']
    assert record.sha(STAGE/cat['new_decisions']['path']) == cat['new_decisions']['gzip_sha256']
    return {'accepted_split_parent_bindings_reopened': 3, 'old_gaussian_raw_binary_reports_reopened': 3,
            'predecessor_freezes_reopened': 2, 'failed_capture_or_API_records_preserved': 3, 'complete_decision_tapes_reopened': 2,
            'old_Gaussian_raw_or_necessary_proofs_regenerated': False}

def contracts(check=False):
    from research_contracts import validate, verify_payloads
    scientific = pins()
    p = record.load(STAGE/'protocol.json')
    path = OUT/'gate-affinity-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    cat = record.load(OUT/'gate-affinity-lineage.json')
    reopened = graph(cat)
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != p['units']:
            found.append({'code': 'Gate_affinity_units_refused', 'path': 'units'})
        return found
    prefix = 'successors/gate-affinity-v1.0.2/'
    payloads = [('original-freeze', 'successors/gate-affinity-v1/freeze.json'), ('freeze', prefix+'freeze.json'),
                ('source-binding', prefix+'source-binding.json'), ('study', prefix+'results/study.json'), ('audit', prefix+'results/audit.json'),
                ('decisions', prefix+'results/decisions.csv.gz'), ('analysis', 'docs/results/2026/11-21/gate-affinity-analysis.json'),
                ('lineage', 'docs/results/2026/11-21/gate-affinity-lineage.json')]
    artifacts, checks = [], []
    for label, payload in payloads:
        producer = record.ORIGINAL_PIN if label == 'original-freeze' else scientific['freeze.json']
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-07:gate-affinity:1.0.2:'+label, 'project_id': 'AE-07',
               'artifact_type': 'ConditionalBinaryGateAffinityCertificate', 'producer_version': 'sha256:'+producer,
               'payload_schema': 'ae07/gate-affinity/'+label+'/1.0.2', 'payload_path': payload,
               'payload_sha256': record.sha(OWNER/payload), 'units': p['units'], 'evidence_class': 'derived',
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+producer,
                              'source_refs': ['urn:sha256:'+scientific['freeze.json'], 'urn:sha256:'+record.ORIGINAL_PIN], 'parent_artifact_ids': []},
               'limitations': ['Conditional known-pair,equal-prior,uniform independent threshold-one Poisson gates;not physical detection,POD,unknown-width/composite inference or native classifier validation.',
                               'Same576source pairs/589824pixels/414DNaliases and41472matched gate roles. Reference exposure is not detected crop counts,physical time or calibrated radiometry.',
                               'Bernoulli affinity gives sufficient risk bounds and theorem-threshold brackets,not exact actual optimal gate counts or optimal/adaptive schedules. Inherited raw/necessary/collision proofs stay pinned evidence.',
                               'Primary and audit share source/Fraction/IO/written theory;independent log verification uses positive exponentials rather than primary logseries. Not a formal proof assistant or independent physical/human review.',
                               'Original float-grid refusal and incomplete-record-adapter refusal remain.1.0.2uses exact intended integer grid and complete utility API with unchanged frozen mathematical/scientific code. Exposed failed computations are not independent confirmation.',
                               'No new image,source body,measurement,environment,publication,hardware,operating authority or recovered-laptop merge. Source export/fresh install/archived replay remain storage-gated. Old native detector negatives and strict3.11analysis failure stay unretired. FNDvalidates bytes/structure,not physical truth.']}
        assert not errors(obj), errors(obj)
        target = OUT/('gate-affinity-'+label+'.artifact.json')
        if check:
            assert target.read_bytes() == record.encoded(obj)
        else:
            record.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': record.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['reference_exposure'] = 's'
            found = errors(fake)
            assert found
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    graph_checks = []
    for kind in ['forged-parent-source', 'missing-preserved-failure', 'forged-new-decisions']:
        fake = copy.deepcopy(cat)
        if kind == 'forged-parent-source':
            fake['parent_sources']['raw']['sha256'] = '0'*64
        elif kind == 'missing-preserved-failure':
            fake['failed_captures'].pop()
        else:
            fake['new_decisions']['gzip_sha256'] = '0'*64
        graph_checks.append(refused(kind, lambda: graph(fake)))
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks, 'structured_tamper_refusals': len(checks),
              'transitive_source_graph': reopened, 'transitive_refusals': len(graph_checks), 'graph_checks': graph_checks,
              'FND_source_changed': False, 'physical_validation': False}
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'tamper_refusals': len(checks), 'graph_refusals': len(graph_checks)}).decode(), end='')

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
