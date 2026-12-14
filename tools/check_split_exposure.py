"""Whole-record scientific refusals and derived-only pinned FND01 artifacts."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/split-exposure-v1';OUT=OWNER/'docs/results/2026/11-21'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import record
import audit
from analyze_split_exposure import FREEZE,STUDY,AUDIT

def negative(check=False):
    d=record.load(STAGE/'results/study.json');tape=record.read_tape(STAGE/'results/decisions.json.gz')
    assert audit.verify(d,tape,FREEZE,STUDY)==record.load(STAGE/'results/audit.json') and record.sha(STAGE/'results/audit.json')==AUDIT
    mutations=[('missing-image',lambda d,t:d['images'].pop()),('wrong-image-source',lambda d,t:d['images'][0].update(source_row_sha256='0'*64)),
        ('squared-moment-zero',lambda d,t:d['images'][0].update(sum_u_squared=['0','0'])),('foreign-pair',lambda d,t:d['pairs'][0].update(indices=[0,575])),
        ('missing-exposure',lambda d,t:d['exposures'].pop()),('collision-factor-zero',lambda d,t:d['exposures'][0].update(collision_coefficient_bounds=['0','0'])),
        ('reference-equals-detected',lambda d,t:d['exposures'][0].update(expected_detected_crop_photons_under_hypotheses=[['100','100'],['100','100']])),
        ('false-sufficient-count',lambda d,t:d['exposures'][-1]['targets'][-1]['sufficient'].update(gate_count=1)),
        ('forged-predecessor',lambda d,t:d['exposures'][-1]['targets'][-1]['sufficient'].update(bound_at_previous='0')),
        ('raw-status-promoted',lambda d,t:d['exposures'][0]['targets'][0].update(accepted_raw_status='IDEAL_COUNT_CLASSIFIER_EXISTS')),
        ('necessary-erased',lambda d,t:d['pairs'][0]['accepted_necessary_gate_cards'][0].update(first_not_excluded=1)),
        ('convergence-erased',lambda d,t:d.update(fixed_exposure_risk_convergence_proved=False)),
        ('physical-validation',lambda d,t:d.update(physical_validation=True)),('exact-optimal-budget',lambda d,t:d['limits'].update(exact_optimal_gate_budget_established=True)),
        ('denominator-changed',lambda d,t:d['counts'].update(finite_gate_decisions=41471)),('new-measurement',lambda d,t:d.update(new_measurements=1)),
        ('missing-decision',lambda d,t:t.pop()),('false-decision-existence',lambda d,t:t[0].update(status='UNIFORM_SPLIT_CLASSIFIER_EXISTS')),
        ('false-risk-upper',lambda d,t:t[-1].update(upper_risk_bound='0')),('gate-swap',lambda d,t:t[0].update(gate_count=100)),
        ('exclusion-reason-erased',lambda d,t:t[0].update(exclusion_reasons=[])),('clock-unit-forgery',lambda d,t:d['units'].update(reference_exposure='s'))]
    checks=[]
    for name,mutate in mutations:
        fake,ft=copy.deepcopy(d),copy.deepcopy(tape);mutate(fake,ft)
        try:audit.verify(fake,ft,FREEZE,STUDY)
        except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as e:checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'split_exposure_certificate_refused','message':str(e)}]})
        else:raise AssertionError('complete record corruption admitted:'+name)
    result={'status':'PASS','positive_complete_audit':True,'complete_report_refusals':len(checks),'checks':checks,'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'audit_sha256':AUDIT}
    path=OUT/'split-exposure-negative.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_refusals':len(checks)})

def contracts(check=False):
    from research_contracts import validate,verify_payloads
    p=record.checked(FREEZE);record.sources(p);path=OUT/'split-exposure-fnd.json';created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix='successors/split-exposure-v1/';payloads=[('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),('decisions',prefix+'results/decisions.json.gz'),('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-21/split-exposure-analysis.json')]
    refs=['urn:sha256:'+FREEZE]+['urn:sha256:'+s['sha256'] for _,s in sorted(p['sources'].items())]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=p['units']:found+=[{'code':'split_exposure_units','path':'units'}]
        if obj['provenance']['source_refs']!=refs:found+=[{'code':'split_exposure_source_graph','path':'provenance.source_refs'}]
        return found
    artifacts=[];checks=[];graph=[]
    for label,payload in payloads:
        obj={'schema_version':'0.1.0','artifact_id':'AE-07:split-exposure:1.0.0:'+label,'project_id':'AE-07','artifact_type':'ConditionalFixedExposureBinaryTesting','producer_version':'sha256:'+FREEZE,'payload_schema':'ae07/split-exposure/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),'units':dict(p['units']),'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':refs,'parent_artifact_ids':[]},'limitations':['Known simple pairs,equal priors,ideal independent threshold-one Poisson gates. Conditional coupling theorem and fixed-source arithmetic;no physical sensor,noise,clock or radiometry calibration.','E is full-white reference exposure summed over gates,not equal detected crop photons. Actual expected counts are hypothesis-specific E*sum(u). No physical time,frame rate or gate-overhead feasibility claim.','Finite sufficient gate counts and old necessary counts bound different conservative certificates. No exact optimal count or uniform-schedule optimal Bayes-risk assertion.','All parent cases,DN aliases,raw-risk results and native negative findings retained. No unknown-width recovery,native detection,POD,packet or maintenance authority.','Audit shares source axes,probability theory and stdlib. Not independent physical confirmation,human review or formal proof checking.']}
        assert not errors(obj),errors(obj);target=OUT/('split-exposure-'+label+'.artifact.json')
        if check:assert target.read_bytes()==record.encoded(obj)
        else:record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['reference_exposure']='s'
            found=errors(fake);assert found;checks.append({'artifact':label,'tamper':kind,'rejected':True,'structured_errors':found})
        if label=='study':
            for kind in ['erased','foreign','reordered']:
                fake=copy.deepcopy(obj)
                if kind=='erased':fake['provenance']['source_refs']=[]
                elif kind=='foreign':fake['provenance']['source_refs'][-1]='urn:sha256:'+'0'*64
                else:fake['provenance']['source_refs']=list(reversed(refs))
                found=errors(fake);assert found;graph.append({'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'tamper_refusals':len(checks),'source_reference_graph_refusals':len(graph),'checks':checks,'source_reference_graph_checks':graph,'new_dataset_issued':False,'new_measurements':0,'physical_validation':False,'FND_source_changed':False}
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','artifacts':len(artifacts),'tamper_refusals':len(checks),'source_reference_graph_refusals':len(graph)})

if __name__=='__main__':
    c=argparse.ArgumentParser();c.add_argument('mode',choices=['negative','contracts']);c.add_argument('--check',action='store_true');a=c.parse_args();globals()[a.mode](a.check)
