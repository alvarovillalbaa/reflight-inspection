"""Complete-report refusals and derived-only unit/provenance interchange."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/gaussian-sampling-v1'
OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import record
import audit
from analyze_gaussian_sampling import FREEZE,STUDY


def negative(check=False):
    original=record.load(STAGE/'results/study.json')
    mutations=[
        ('missing-raster','early',lambda d:d['rows'].pop()),
        ('foreign-geometry','early',lambda d:d['rows'][0]['definition'].update(width='1')),
        ('invalid-axis-probability','early',lambda d:d['rows'][0]['axes']['x'][0].__setitem__(1,2**81)),
        ('false-transverse-variance','early',lambda d:d['rows'][0].update(transverse_variance='4')),
        ('false-DN-digest','early',lambda d:d['rows'][0].update(quantized_uint8_sha256='0'*64)),
        ('crop-renormalized','early',lambda d:d['rows'][0].update(lost_flux_bounds=['0','0'])),
        ('moments-promoted-to-estimates','early',lambda d:d['rows'][0].update(moments_estimated_from_pixels=True)),
        ('physical-validation-promotion','early',lambda d:d['limits'].update(physical_detection_or_width_validated=True)),
        ('noise-coverage-promotion','early',lambda d:d['limits'].update(noise_budget_coverage_validated=True)),
        ('native-features-promotion','early',lambda d:d['limits'].update(native_features_or_packets_produced=True)),
        ('ideal-separation-erased','late',lambda d:d['pairs'][0].update(distance_bounds_units_2neg40_DN=[0,0])),
        ('error-box-status-promoted','late',lambda d:d['pairs'][0]['bounded_error'][0].update(status='OVERLAP'))]
    checks=[]
    for name,_,mutate in mutations:
        fake=copy.deepcopy(original);mutate(fake)
        try:audit.verify(fake,FREEZE,STUDY)
        except (ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as exc:
            checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'Gaussian_information_refused','message':str(exc)}]})
        else:raise AssertionError('complete-report corruption admitted:'+name)
    result={'status':'PASS','complete_report_corruptions_refused':len(checks),'checks':checks,
            'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY}
    path=OUT/'gaussian-sampling-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);receipt=OUT/'gaussian-sampling-fnd.json'
    created=record.load(receipt)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix='successors/gaussian-sampling-v1/'
    payloads=[('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),
              ('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-19/gaussian-sampling-analysis.json')]
    # Pixel pitch and digital-number scales are explicitly normalized model coordinates.
    units={k:'1' for k in ['pixel_pitch_coordinate','normalized_DN','PSF_variance_in_pixel_pitch_squared','fourth_cumulant_in_pixel_pitch_fourth','normalized_DN_pixel_area']}
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units:found += [{'code':'normalized_optical_coordinate_units','path':'units'}]
        return found
    artifacts,checks=[],[]
    for label,path in payloads:
        obj={'schema_version':'0.1.0','artifact_id':'AE-07:gaussian-sampling:1.0.0:'+label,'project_id':'AE-07',
            'artifact_type':'ConditionalGaussianImageInformation','producer_version':'sha256:'+FREEZE,
            'payload_schema':'ae07/gaussian-sampling/'+label+'/1.0.0','payload_path':path,'payload_sha256':record.sha(OWNER/path),
            'units':dict(units),'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,
                'source_refs':['urn:sha256:'+FREEZE],'parent_artifact_ids':[]},
            'limitations':['Authored continuous rectangles,linear DN,Gaussian PSFs and source-exposed equal-flux parameters;no new specimen,camera image,independent empirical holdout or physical measurement.',
                'Coordinates are pixel-pitch units and digital-number model coordinates,not physical length,radiometry or material crack opening. No pixel scale or PSF calibration is inferred.',
                'Variance matching changes only the transverse Gaussian blur by an authored width-dependent assignment;longitudinal blur stays common. It is not measured parameter identification.',
                'Ideal continuum moments are not estimated from finite DN rasters. Gaussian tails beyond the crop and conservative numerical pads remain;no crop renormalization or compact-support conservation claim.',
                'Bounded-error boxes are deterministic prequantization sensitivities,not photon/read-noise distributions,confidence coverage or an extra quantization error. Equality is channel-specific and does not qualify width recovery.',
                'Independent finer exp/integral arithmetic shares the Gaussian/separable model and rational backend. No formal proof checker,physical detection/POD,calibrated probability,native feature/packet,maintenance release or operating authority.']}
        assert not errors(obj),errors(obj);target=OUT/('gaussian-sampling-'+label+'.artifact.json')
        if check:assert target.read_bytes()==record.encoded(obj)
        else:record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['pixel_pitch_coordinate']='m'
            found=errors(fake);assert found
            checks.append({'artifact':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
            'new_dataset_issued':False,'new_measurements':0,'physical_validation':False,'FND_source_changed':False}
    if check:assert receipt.read_bytes()==record.encoded(result)
    else:record.write(receipt,result)
    print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
