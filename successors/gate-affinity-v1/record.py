"""Strict source identities and bounded records;no image/noise simulation."""
from contextlib import contextmanager
from fractions import Fraction as F
from functools import lru_cache
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = OWNER/'successors/split-exposure-v1'
VERSION = 'ae07/gate-affinity/1.0.0'
PINS = {'freeze.json': 'a908fa3cb340ba3a60f5b7b8a6cbec96db04b3b419e705278f693a611ea54912',
        'results/study.json': 'e29c16ccabd7ad6d4f3bd10aa898199a95625f09b66b6ca4040e0aab2a19ea8d',
        'results/audit.json': '73cdabf1b41a27c16b5ec2e086e1aa6bb2cdabd9e8709431e04e32e552c9b91c'}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def pack(v):
    if isinstance(v, F):
        return str(v)
    if isinstance(v, dict):
        return {k: pack(x) for k, x in v.items()}
    return list(map(pack, v)) if isinstance(v, (list, tuple)) else v

def encoded(v):
    return (json.dumps(pack(v), sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()

def digest(v):
    return hashlib.sha256(encoded(v)).hexdigest()

def load(path):
    def unique(items):
        d = {}
        for k, v in items:
            if k in d:
                raise ValueError('duplicate JSON key')
            d[k] = v
        return d
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique,
                      parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))

def write(path, value):
    raw = encoded(value)
    assert len(raw) <= 8388608
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)

def compress(raw):
    assert len(raw) <= 33554432
    out = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=out, compresslevel=9, mtime=0) as f:
        f.write(raw)
    value = out.getvalue()
    assert len(value) <= 8388608
    return value

def tape(path):
    assert path.stat().st_size <= 8388608
    with gzip.open(path, 'rb') as f:
        raw = f.read(33554433)
    assert len(raw) <= 33554432 and compress(raw) == path.read_bytes()
    return raw

def module(label, path):
    s = importlib.util.spec_from_file_location(label, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

@lru_cache(maxsize=2)
def arithmetic(secondary=False):
    path = OWNER/'successors/photon-affinity-v1'/('audit.py' if secondary else 'kernel.py')
    return module('_gate_old_secondary' if secondary else '_gate_old_primary', path)

@lru_cache(maxsize=1)
def parent():
    for n, h in PINS.items():
        assert sha(PARENT/n) == h
    d, a = load(PARENT/'results/study.json'), load(PARENT/'results/audit.json')
    assert d['status'] == a['status'] == 'PASS' and a['study_sha256'] == PINS['results/study.json']
    return d

def gaussian():
    d = parent()
    item = d['sources']['gaussian']
    assert sha(OWNER/item['path']) == item['sha256']
    return load(OWNER/item['path'])

def old_decisions():
    d = parent()
    path = PARENT/'results/decisions.json.gz'
    assert sha(path) == d['decision_tape_sha256']
    with gzip.open(path, 'rb') as f:
        raw = f.read(33554433)
    assert len(raw) <= 33554432
    return json.loads(raw)

def checked(pin):
    assert sha(HERE/'freeze.json') == pin
    for base, files in [(HERE, load(HERE/'freeze.json')['files_sha256']), (OWNER, load(HERE/'source-binding.json')['owner_files'])]:
        for n, h in files.items():
            p = Path(n)
            path = base/n
            assert not p.is_absolute() and '..' not in p.parts and not path.is_symlink() and path.resolve().is_relative_to(base)
            assert sha(path) == h, n
    parent.cache_clear()
    parent()
    return load(HERE/'protocol.json')
