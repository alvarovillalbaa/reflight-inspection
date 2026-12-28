"""Pinned immutable records and bounded canonical compressed decisions."""
import gzip
import hashlib
import io
import json
from pathlib import Path

STAGE=Path(__file__).resolve().parent;OWNER=STAGE.parents[1];VERSION='ae07/split-exposure/1.0.0'

def load(path):
    def unique(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate key:'+k)
            d[k]=v
        return d
    return json.loads(Path(path).read_bytes(),object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))

def encoded(obj):return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def digest(obj):return hashlib.sha256(encoded(obj)).hexdigest()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write(path,obj):
    path=Path(path);data=encoded(obj)
    if len(data)>8388608:raise ValueError('bounded JSON')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data)

def tape_bytes(rows):
    data=(json.dumps(rows,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    if len(data)>33554432:raise ValueError('uncompressed tape cap')
    b=io.BytesIO()
    with gzip.GzipFile(filename='',mode='wb',fileobj=b,compresslevel=9,mtime=0) as f:f.write(data)
    raw=b.getvalue()
    if len(raw)>8388608:raise ValueError('compressed tape cap')
    return raw

def read_tape(path):
    path=Path(path)
    if path.stat().st_size>8388608:raise ValueError('compressed tape cap')
    with gzip.open(path,'rb') as f:raw=f.read(33554433)
    if len(raw)>33554432:raise ValueError('uncompressed tape cap')
    rows=json.loads(raw)
    if tape_bytes(rows)!=path.read_bytes():raise ValueError('noncanonical tape')
    return rows

def checked(pin):
    if sha(STAGE/'freeze.json')!=pin:raise ValueError('external freeze pin')
    for base,bindings in [(STAGE,load(STAGE/'freeze.json')['files_sha256']),(OWNER,load(STAGE/'source-binding.json')['owner_files'])]:
        for n,h in bindings.items():
            p=(base/n).resolve()
            if not p.is_relative_to(base) or sha(p)!=h:raise ValueError('frozen source:'+n)
    p=load(STAGE/'protocol.json')
    if p['version']!=VERSION:raise ValueError('version')
    return p

def sources(p):
    result={}
    for label,s in p['sources'].items():
        path=(OWNER/s['path']).resolve()
        if not path.is_relative_to(OWNER) or sha(path)!=s['sha256']:raise ValueError('source pin:'+label)
        result[label]=load(path)
    return result
