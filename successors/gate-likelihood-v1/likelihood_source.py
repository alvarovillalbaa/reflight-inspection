"""Bind the accepted adaptive tape and its two known intensity arrays."""

from collections import Counter
import csv
from hashlib import sha256
import io
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ADAPTIVE = HERE.parent/'adaptive-gates-v1'
sys.path.insert(0,str(ADAPTIVE))
from inputs import EXISTS, IMPOSSIBLE, UNRESOLVED, load_inputs, matching_rows, need, record
sys.path.remove(str(ADAPTIVE))


def source(protocol):
    for name,pin in protocol['source_files_sha256'].items():
        need(record.sha(OWNER/name)==pin,f'pinned input {name}')
    freeze = record.load(ADAPTIVE/'freeze.json')
    previous = record.load(ADAPTIVE/'protocol.json')
    need(freeze['before_first_complete_matrix'] and freeze['version']==previous['version'] and
         freeze['source_files_sha256']==previous['source_files_sha256'],'accepted adaptive protocol')
    for name,pin in freeze['files_sha256'].items():
        need(record.sha(ADAPTIVE/name)==pin,f'unchanged adaptive implementation {name}')
    known,audit = [record.load(ADAPTIVE/'results'/f'{kind}.json') for kind in ('study','audit')]
    pin = protocol['source_files_sha256']['successors/adaptive-gates-v1/freeze.json']
    need(known['status']==audit['status']=='PASS' and known['freeze_sha256']==audit['freeze_sha256']==pin and
         known['counts']==audit['counts'],'audited adaptive predecessor')
    tape = record.tape(ADAPTIVE/'results/decisions.csv.gz')
    need(sha256(tape).hexdigest()==known['canonical_grid_sha256'],'accepted grid bytes')
    prior,images,_,uniform,ancestor = load_inputs(previous)
    decoded = list(csv.DictReader(io.StringIO(tape.decode('ascii'))))
    counts = Counter()
    roles = []
    for old,(index,pair,E,K,alpha,uniform_status,reasons) in zip(
            decoded,matching_rows(previous,prior,uniform,ancestor),strict=True):
        status = old['status']
        need((int(old['row']),int(old['pair']),int(old['E']),int(old['K']),old['alpha'],old['prior_status'],
              old['prior_reasons'])==(index,pair,E,K,alpha,uniform_status,'|'.join(reasons)), 'matched source role')
        need(status in (EXISTS,IMPOSSIBLE,UNRESOLVED) and
             (uniform_status==UNRESOLVED or uniform_status==status),'retained prior dispositions')
        counts[status] += 1
        roles.append((index,pair,E,K,alpha,status))
    need(len(roles)==protocol['decisions'] and dict(counts)==known['counts']['decision_statuses'] and
         counts[UNRESOLVED]==protocol['earlier_unresolved'] and
         len(prior['pairs'])==protocol['pairs'],'complete accepted comparison')
    return prior['pairs'],{im['index']:im for im in images},roles


def intensity_bounds(row):
    contrast = int(row['definition']['contrast'])
    unit = 1<<row['axis_bits']
    base = 240*unit**2
    den = 255*unit**2
    return [(base-contrast*x1*y1,base-contrast*x0*y0,den)
            for y0,y1 in row['axes']['y'] for x0,x1 in row['axes']['x']]


def separate_pixels(row):
    n = 1<<row['axis_bits']
    amount = int(row['definition']['contrast'])
    axes = row['axes']
    result = []
    for i in range(len(axes['x'])*len(axes['y'])):
        y,x = divmod(i,len(axes['x']))
        l = amount*axes['x'][x][0]*axes['y'][y][0]
        u = amount*axes['x'][x][1]*axes['y'][y][1]
        result.append((240*n*n-u,240*n*n-l,255*n*n))
    return result


def groups(pair, indexed, pixels, independent):
    raster = separate_pixels if independent else intensity_bounds
    a,b = [raster(indexed[i]) for i in pair['indices']]
    need(len(a)==len(b)==pixels,'full frame')
    need(all(0<lo<=hi<=den for im in (a,b) for lo,hi,den in im),'positive normalized intensity')
    return Counter(zip(a,b,strict=True))
