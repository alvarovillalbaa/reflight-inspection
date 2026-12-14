"""Strict pinned successor records,without changing historical science."""
import hashlib
import json
from pathlib import Path

STAGE = Path(__file__).resolve().parent
OWNER = STAGE.parents[1]
VERSION = 'ae07/binary-gate/1.0.0'


def load(path):
    def unique(items):
        d = {}
        for k, v in items:
            if k in d:
                raise ValueError('duplicate key:'+k)
            d[k] = v
        return d
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, obj):
    path = Path(path)
    data = encoded(obj)
    if len(data) > 8388608:
        raise ValueError('bounded evidence')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(data)


def checked(pin):
    if sha(STAGE/'freeze.json') != pin:
        raise ValueError('external freeze pin')
    for name, h in load(STAGE/'freeze.json')['files_sha256'].items():
        path = (STAGE/name).resolve()
        if not path.is_relative_to(STAGE) or sha(path) != h:
            raise ValueError('frozen file:'+name)
    for name, h in load(STAGE/'source-binding.json')['owner_files'].items():
        path = (OWNER/name).resolve()
        if not path.is_relative_to(OWNER) or sha(path) != h:
            raise ValueError('parent source:'+name)
    p = load(STAGE/'protocol.json')
    if p['version'] != VERSION:
        raise ValueError('version')
    return p
