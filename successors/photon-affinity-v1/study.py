"""Complete source-exposed pair cohort with no sampled photons or native labels."""
import argparse
import time
import kernel
import record


def run(p,pin):
    began = time.monotonic()
    parent = record.load(record.OWNER/p['parent_report'])
    images = [kernel.gray(r) for r in parent['rows']]
    if len(images) != p['images'] or any(len(v) != p['pixels_per_image'] for v in images) or len(parent['pairs']) != p['pairs']:
        raise ValueError('complete source cohort')
    pairs, roles = [], []
    for index,pair in enumerate(parent['pairs']):
        a,b = pair['indices']
        d = kernel.distance(images[a],images[b])
        pairs.append({'pair_index':index,'indices':[a,b],'group':pair['group'],
                      'parent_DN_equal':pair['quantized_equal'],'distance_bounds':[str(v) for v in d]})
        for photons in p['full_white_expected_photons_per_pixel']:
            affinity,risk = kernel.bounds(d,photons)
            roles.append({'pair_index':index,'full_white_expected_photons_per_pixel':photons,
                          'affinity_bounds':affinity,'binary_equal_prior_risk_bounds':risk,
                          'targets':[{'alpha':t,'status':kernel.decision(risk,t)} for t in p['binary_equal_prior_error_targets']]})
        if time.monotonic()-began > p['phase_wall_seconds']:
            raise ValueError('primary wall cap')
    statuses = ['TARGET_IMPOSSIBLE','IDEAL_COUNT_CLASSIFIER_EXISTS','UNRESOLVED']
    summary = {'images':len(images),'pairs':len(pairs),'exposure_roles':len(roles),'target_roles':sum(len(r['targets']) for r in roles),
               'parent_DN_equal_pairs':sum(r['parent_DN_equal'] for r in pairs),
               'positive_distance_lower_bounds':sum(kernel.F(r['distance_bounds'][0])>0 for r in pairs),
               'by_exposure':{str(n):{t:{s:sum(c['status']==s for r in roles if r['full_white_expected_photons_per_pixel']==n for c in r['targets'] if c['alpha']==t) for s in statuses} for t in p['binary_equal_prior_error_targets']} for n in p['full_white_expected_photons_per_pixel']},
               'new_measurements':0}
    return {'version':record.VERSION,'freeze_sha256':pin,'parent_report_sha256':record.sha(record.OWNER/p['parent_report']),
            'channel':p['channel'],'binary_task':p['binary_task'],'pairs':pairs,'roles':roles,'summary':summary,'limits':p['limits']}


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256');args=parser.parse_args()
    p=record.checked(args.freeze_sha256);path=record.STAGE/'results/study.json'
    result=run(p,args.freeze_sha256)
    if args.action=='capture':record.write(path,result)
    elif record.sha(path)!=args.study_sha256 or path.read_bytes()!=record.encoded(result):raise ValueError('strict primary replay mismatch')
    print({'status':'PASS','freeze_sha256':args.freeze_sha256,'study_sha256':record.sha(path),'summary':result['summary']})
