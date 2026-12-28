"""Complete exposed pair cohort; no random samples or native detector calls."""
import argparse
import time
import kernel
import record


def run(p,pin):
    began = time.monotonic()
    source = record.OWNER/p['parent_report']
    parent = record.load(source)
    images = [kernel.gray(r) for r in parent['rows']]
    if len(images) != p['images'] or any(len(v) != p['pixels_per_image'] for v in images) or len(parent['pairs']) != p['pairs']:
        raise ValueError('complete source cohort')
    c = kernel.constant()
    pairs, roles = [], []
    counts = {str(k):{t:{} for t in p['binary_equal_prior_error_targets']} for k in p['gate_budgets']}
    for index,pair in enumerate(parent['pairs']):
        a,b = pair['indices']
        theta = kernel.theta(images[a],images[b],kernel.F(c['sharp_scalar_constant_bounds'][1]))
        base = max(kernel.F(0),1-theta) if theta is not None else None
        cards = [{'alpha':t,**kernel.threshold(base,t,p['primary']['maximum_gate_search'])} for t in p['binary_equal_prior_error_targets']] if base is not None else []
        pairs.append({'pair_index':index,'indices':[a,b],'group':pair['group'],
                      'parent_DN_equal':pair['quantized_equal'],
                      'status':'SUPPORTED' if base is not None else 'UNSUPPORTED_NONPOSITIVE_INTENSITY',
                      'theta_upper':str(theta) if theta is not None else None,
                      'one_gate_affinity_lower':str(base) if base is not None else None,'necessary_gate_cards':cards})
        for k in p['gate_budgets']:
            targets = []
            for t in p['binary_equal_prior_error_targets']:
                if base is None:
                    status,q,bits = 'UNSUPPORTED_NONPOSITIVE_INTENSITY',None,None
                else:
                    status,q,bits = kernel.compare(base,k,t)
                targets.append({'alpha':t,'status':status,'square_affinity_certificate':q,'power_bits':bits,
                                'risk_lower':kernel.risk_lower(q[0]) if q is not None else None})
                counts[str(k)][t][status] = counts[str(k)][t].get(status,0)+1
            roles.append({'pair_index':index,'independent_gates':k,'targets':targets})
        if time.monotonic()-began > p['phase_wall_seconds']:
            raise ValueError('primary phase cap')
    summary = {'images':len(images),'pairs':len(pairs),'gate_roles':len(roles),
               'target_roles':sum(len(r['targets']) for r in roles),'threshold_cards':sum(len(r['necessary_gate_cards']) for r in pairs),
               'supported_pairs':sum(r['status']=='SUPPORTED' for r in pairs),
               'parent_DN_equal_pairs':sum(r['parent_DN_equal'] for r in pairs),'by_gates':counts,'new_measurements':0}
    return {'version':record.VERSION,'freeze_sha256':pin,'parent_report_sha256':record.sha(source),
            'parent_photon_report_sha256':record.sha(record.OWNER/p['parent_photon_report']),
            'channel':p['channel'],'binary_task':p['binary_task'],'constant_certificate':c,
            'pairs':pairs,'roles':roles,'summary':summary,'limits':p['limits']}


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256');args=parser.parse_args()
    p=record.checked(args.freeze_sha256);path=record.STAGE/'results/study.json'
    result=run(p,args.freeze_sha256)
    if args.action=='capture':record.write(path,result)
    elif record.sha(path)!=args.study_sha256 or path.read_bytes()!=record.encoded(result):raise ValueError('strict primary replay')
    print({'status':'PASS','study_sha256':record.sha(path),'summary':result['summary']})
