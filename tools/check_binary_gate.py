"""Complete report mutations and bounded derived-only FND01 exchange."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/binary-gate-v1'
OUT=OWNER/'docs/results/2026/11-21'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import record
import audit
from analyze_binary_gate import FREEZE,STUDY,AUDIT


def negative(check=False):
    report=record.load(STAGE/'results/study.json')
    baseline=audit.verify(report,FREEZE,STUDY)
    assert baseline==record.load(STAGE/'results/audit.json') and record.sha(STAGE/'results/audit.json')==AUDIT
    mutations=[('missing-gate-role',lambda d:d['roles'].pop()),
        ('foreign-pair',lambda d:d['pairs'][0].update(indices=[0,575])),
        ('constant-root-forgery',lambda d:d['constant_certificate'].update(root_bounds=['1','2'])),
        ('zero-sharp-constant',lambda d:d['constant_certificate'].update(sharp_scalar_constant_bounds=['0','0'])),
        ('erased-theta',lambda d:d['pairs'][0].update(theta_upper='0')),
        ('false-affinity-base',lambda d:d['pairs'][0].update(one_gate_affinity_lower='0')),
        ('source-unsupported-hidden',lambda d:d['pairs'][0].update(status='UNSUPPORTED_NONPOSITIVE_INTENSITY')),
        ('missing-threshold',lambda d:d['pairs'][0]['necessary_gate_cards'].pop()),
        ('nonadjacent-threshold',lambda d:d['pairs'][0]['necessary_gate_cards'][0].update(first_not_excluded=1)),
        ('one-gate-achievability',lambda d:d['roles'][0]['targets'][0].update(status='BOUND_NOT_EXCLUDING')),
        ('affinity-erased',lambda d:d['roles'][0]['targets'][0].update(square_affinity_certificate=['0','0'])),
        ('risk-erased',lambda d:d['roles'][0]['targets'][0].update(risk_lower='0')),
        ('exposure-role-swap',lambda d:d['roles'][0].update(independent_gates=100)),
        ('missing-target',lambda d:d['roles'][0]['targets'].pop()),
        ('necessary-promoted-sufficient',lambda d:d['limits'].update(sufficient_gate_budget_established=True)),
        ('physical-calibration',lambda d:d['limits'].update(physical_sensor_or_radiometry_calibrated=True)),
        ('denominator-forgery',lambda d:d['summary'].update(target_roles=8639))]
    checks=[]
    for name,mutate in mutations:
        fake=copy.deepcopy(report);mutate(fake)
        try:audit.verify(fake,FREEZE,STUDY)
        except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as e:
            checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'binary_gate_certificate_refused','message':str(e)}]})
        else:raise AssertionError('complete report corruption admitted:'+name)
    result={'status':'PASS','positive_complete_audit':True,'complete_report_refusals':len(checks),
            'checks':checks,'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'audit_sha256':AUDIT}
    path=OUT/'binary-gate-negative.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_refusals':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);path=OUT/'binary-gate-fnd.json'
    created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix='successors/binary-gate-v1/'
    payloads=[('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),
              ('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-21/binary-gate-analysis.json')]
    units={name:'1' for name in ['normalized_linear_gray','independent_gate_count','sharp_scalar_speed_constant','Hellinger_affinity','binary_equal_prior_error_probability']}
    def errors(obj):
        e=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units:e += [{'code':'binary_gate_units','path':'units'}]
        return e
    artifacts=[];checks=[]
    for label,payload in payloads:
        obj={'schema_version':'0.1.0','artifact_id':'AE-07:binary-gate:1.0.0:'+label,'project_id':'AE-07',
            'artifact_type':'ConditionalBinaryGateInformation','producer_version':'sha256:'+FREEZE,
            'payload_schema':'ae07/binary-gate/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),
            'units':dict(units),'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+FREEZE],'parent_artifact_ids':[]},
            'limitations':['Authored threshold-one independent Poisson binary gates on all retained known Gaussian image pairs. Linear radiometry and independence are assumptions;no measured sensor,noise or physical exposure calibration.',
                'Uniform lower error bound over fixed nonnegative exposure schedules common to both hypotheses. No adaptive exposure,spatial oversampling,physical time,frame rate or total photon budget claim.',
                'Gate counts are necessary for this conservative certificate to stop excluding a target. They are not sufficient,no exact optimal gate threshold or classifier existence is established.',
                'Known simple pairs,equal priors,unit cost. No composite width recovery,physical POD,native detector,packet,maintenance release or operating authority.',
                'Audit shares source Gaussian enclosures and theory. Separate arithmetic is not an independent physical observation or formal proof checker. Earlier count and deterministic-DN channels remain distinct.']}
        assert not errors(obj),errors(obj)
        target=OUT/('binary-gate-'+label+'.artifact.json')
        if check:assert target.read_bytes()==record.encoded(obj)
        else:record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['independent_gate_count']='s'
            found=errors(fake);assert found
            checks.append({'artifact':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'tamper_refusals':len(checks),'checks':checks,
            'new_dataset_issued':False,'new_measurements':0,'physical_validation':False,'FND_source_changed':False}
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','artifacts':len(artifacts),'tamper_refusals':len(checks)})


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['negative','contracts']);parser.add_argument('--check',action='store_true');args=parser.parse_args();globals()[args.mode](args.check)
