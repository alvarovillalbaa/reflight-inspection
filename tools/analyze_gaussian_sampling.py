"""Complete Gaussian case/axis/separation tables and digital ambiguity readout."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/gaussian-sampling-v1'
OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE))
import record
FREEZE='e59d27826ccf085fd8116693d38caa9629adc57c322ecd1470a6666611d232c9'
STUDY='0fc9918c860e2b4cf88a2fefc69bf6ff9dd817068dd6d85321e32190b277454a'
AUDIT='46334d6ebb505d5139389a4acd2816095727fedd64434fa64f5120b5a3c8a547'


def display(value):
    value=F(value);scale=10**12
    def shown(n):return ('-' if n<0 else '')+str(abs(n)//scale)+'.'+str(abs(n)%scale).zfill(12)
    return [shown((value*scale).__floor__()),shown((value*scale).__ceil__())]


def analyze():
    protocol=record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert audit['status']=='PASS' and audit['summary']==report['summary'] and audit['study_sha256']==STUDY
    cases,axes,pairs,errors,groups=[],[],[],[],[]
    for row in report['rows']:
        d=row['definition']
        cases.append({'case_index':row['index'],**d,'transverse_variance':row['transverse_variance'],'longitudinal_variance':row['longitudinal_variance'],
            'quantized_uint8_sha256':row['quantized_uint8_sha256'] or '', 'unresolved_quantized_pixels':row['unresolved_quantized_pixels'],
            'infinite_plane_flux':row['infinite_plane_flux'],'cropped_flux_lo':row['cropped_flux_bounds'][0],'cropped_flux_hi':row['cropped_flux_bounds'][1],
            'lost_flux_lo':row['lost_flux_bounds'][0],'lost_flux_hi':row['lost_flux_bounds'][1],
            'continuum_transverse_variance':row['ideal_transverse_variance_before_pixels'],
            'continuum_fourth_cumulant':row['ideal_transverse_fourth_cumulant_before_pixels'],'moments_estimated_from_pixels':False})
        for axis,weights in row['axes'].items():
            for position,(lo,hi) in enumerate(weights):
                axes.append({'case_index':row['index'],'axis':axis,'pixel':position,'lower_units_2neg80':lo,'upper_units_2neg80':hi})
    for index,p in enumerate(report['pairs']):
        d=report['rows'][p['indices'][0]]['definition'];lo,hi=p['distance_bounds_units_2neg40_DN']
        pairs.append({'pair_index':index,'group':p['group'],'first_case':p['indices'][0],'second_case':p['indices'][1],
            'distance_lo_units_2neg40_DN':lo,'distance_hi_units_2neg40_DN':hi,'lower_witness_pixel':p['lower_witness_pixel_index'],
            'ideal_separation_certified':p['ideal_separation_certified'],'quantized_equal':p['quantized_equal'] if p['quantized_equal'] is not None else '',
            'distance_lo_outward_DN':display(F(lo,2**40))[0],'distance_hi_outward_DN':display(F(hi,2**40))[1]})
        errors += [{'pair_index':index,'scheme':d['scheme'],'base_variance':d['base_variance'],**c} for c in p['bounded_error']]
    for scheme in protocol['schemes']:
        for v in protocol['base_variances']:
            selected=[p for p in report['pairs'] if report['rows'][p['indices'][0]]['definition']['scheme']==scheme and report['rows'][p['indices'][0]]['definition']['base_variance']==v]
            low=min(p['distance_bounds_units_2neg40_DN'][0] for p in selected);high=max(p['distance_bounds_units_2neg40_DN'][1] for p in selected)
            groups.append({'scheme':scheme,'base_variance':v,'pairs':len(selected),'ideal_separated':sum(p['ideal_separation_certified'] for p in selected),
                'quantized_equal':sum(p['quantized_equal'] is True for p in selected),'quantized_distinct':sum(p['quantized_equal'] is False for p in selected),
                'distance_lower_min_exact':str(F(low,2**40)),'distance_upper_max_exact':str(F(high,2**40)),
                'distance_range_lo_outward_DN':display(F(low,2**40))[0],'distance_range_hi_outward_DN':display(F(high,2**40))[1]})
    tables={'gaussian-sampling-cases.csv':cases,'gaussian-sampling-axes.csv':axes,'gaussian-sampling-pairs.csv':pairs,
            'gaussian-sampling-error-boxes.csv':errors,'gaussian-sampling-groups.csv':groups}
    raw={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        raw[name]=stream.getvalue().encode()
    result={'status':'PASS','version':record.VERSION,'freeze_sha256':FREEZE,'study_sha256':STUDY,'audit_sha256':AUDIT,
        'summary':report['summary'],'groups':groups,'CSV_rows':{k:len(v) for k,v in tables.items()},
        'CSV_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},'limits':report['limits'],
        'raster_files_stored':0,'moments_estimated_from_pixels':False,'noise_budget_coverage_validated':False,'physical_validation':False}
    return result,tables,raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();result,tables,raw=analyze()
    for name,data in raw.items():
        if a.check:assert (OUT/name).read_bytes()==data
        else:
            with (OUT/name).open('xb') as stream:stream.write(data)
    path=OUT/'gaussian-sampling-analysis.json'
    if a.check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','CSV_rows':result['CSV_rows'],'groups':result['groups']})
