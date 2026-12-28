"""Actual report corruptions and derived-only probability/count interchange."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/photon-affinity-v1'
OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import record
import audit
from analyze_photon_affinity import FREEZE,STUDY,AUDIT


def negative(check=False):
    report=record.load(STAGE/'results/study.json')
    baseline=audit.verify(report,FREEZE,STUDY)
    assert baseline==record.load(STAGE/'results/audit.json') and record.sha(STAGE/'results/audit.json')==AUDIT
    mutations=[('missing-exposure',lambda d:d['roles'].pop()),
        ('foreign-pair',lambda d:d['pairs'][0].update(indices=[0,575])),
        ('wrong-DN-channel-diagnostic',lambda d:d['pairs'][0].update(parent_DN_equal=not d['pairs'][0]['parent_DN_equal'])),
        ('negative-information-distance',lambda d:d['pairs'][0].update(distance_bounds=['-1','-1'])),
        ('affinity-erased',lambda d:d['roles'][0].update(affinity_bounds=['0','0'])),
        ('zero-risk-promotion',lambda d:d['roles'][0].update(binary_equal_prior_risk_bounds=['0','0'])),
        ('false-existence-decision',lambda d:d['roles'][0]['targets'][0].update(status='IDEAL_COUNT_CLASSIFIER_EXISTS')),
        ('physical-noise-calibration',lambda d:d['limits'].update(physical_radiometry_or_noise_calibrated=True)),
        ('postquantization-guarantee',lambda d:d['limits'].update(quantized_channel_risk_certified=True)),
        ('denominator-summary-forgery',lambda d:d['summary'].update(target_roles=6911))]
    checks=[]
    for name,mutate in mutations:
        fake=copy.deepcopy(report);mutate(fake)
        try:audit.verify(fake,FREEZE,STUDY)
        except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as e:
            checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'Poisson_information_refused','message':str(e)}]})
        else:raise AssertionError('whole report corruption admitted:'+name)
    result={'status':'PASS','positive_complete_independent_audit':True,'complete_report_corruptions_refused':len(checks),
            'checks':checks,'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'audit_sha256':AUDIT}
    path=OUT/'photon-affinity-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);path=OUT/'photon-affinity-fnd.json'
    created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix='successors/photon-affinity-v1/'
    payloads=[('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),
              ('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-20/photon-affinity-analysis.json')]
    units={name:'1' for name in ['normalized_linear_gray','expected_full_white_photons_per_pixel','squared_root_intensity_distance','Hellinger_affinity','binary_equal_prior_error_probability']}
    def errors(obj):
        e=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units:e += [{'code':'authored_photon_probability_units','path':'units'}]
        return e
    artifacts=[];checks=[]
    for label,payload in payloads:
        obj={'schema_version':'0.1.0','artifact_id':'AE-07:photon-affinity:1.0.0:'+label,'project_id':'AE-07',
            'artifact_type':'ConditionalPoissonBinaryInformation','producer_version':'sha256:'+FREEZE,
            'payload_schema':'ae07/photon-affinity/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),
            'units':dict(units),'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+FREEZE],'parent_artifact_ids':[]},
            'limitations':['Authored independent Poisson counts on unchanged ideal Gaussian linear-gray images. DN-to-photon proportionality and exposures are assumptions,not measured radiometry or calibrated camera noise.',
                'Expected full-white photons per pixel are dimensionless counts,not total detected photons,seconds,joules or a physical pixel-scale measurement. Finite background included;no crop renormalization,read noise,saturation or deterministic DN rounding.',
                'Separate known simple hypothesis pairs and equal priors. No composite unknown-width identification,three-class guarantee,physical POD,confidence coverage or native detector performance.',
                'Lower-bound impossibility persists under common hypothesis-independent postprocessing. Upper-bound existence applies to the complete ideal count vector;no quantized-channel existence claim.',
                'Numerical enclosures share frozen Gaussian source intervals and probability theory;separate arithmetic is not a formal proof checker or independent specimen validation. No native packet,maintenance release or operating authority.']}
        assert not errors(obj),errors(obj)
        target=OUT/('photon-affinity-'+label+'.artifact.json')
        if check:assert target.read_bytes()==record.encoded(obj)
        else:record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['expected_full_white_photons_per_pixel']='J'
            found=errors(fake);assert found
            checks.append({'artifact':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
            'new_dataset_issued':False,'new_measurements':0,'physical_validation':False,'FND_source_changed':False}
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['negative','contracts']);parser.add_argument('--check',action='store_true');args=parser.parse_args();globals()[args.mode](args.check)
