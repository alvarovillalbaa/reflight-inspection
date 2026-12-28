"""Exact-integer input successor;reuse original frozen scientific functions."""
from pathlib import Path
import importlib.util
import sys
HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent/'gate-affinity-v1'
s = importlib.util.spec_from_file_location('_gate_original_record', ORIGINAL/'record.py')
common = importlib.util.module_from_spec(s)
s.loader.exec_module(common)
OWNER, PARENT, PINS = common.OWNER, common.PARENT, common.PINS
VERSION = 'ae07/gate-affinity/1.0.1'
sha, pack, encoded, digest, load, write = common.sha, common.pack, common.encoded, common.digest, common.load, common.write
compress, tape, module = common.compress, common.tape, common.module
arithmetic, parent, gaussian, old_decisions = common.arithmetic, common.parent, common.gaussian, common.old_decisions
ORIGINAL_PIN = '673c78ebc7fc251999177c4537a7c3b35c4ffe8957b10c63439aba947f7122e7'

def original(name):
    return module('_gate_frozen_'+name, ORIGINAL/(name+'.py'))

def checked(pin):
    assert sha(HERE/'freeze.json') == pin and sha(ORIGINAL/'freeze.json') == ORIGINAL_PIN
    for base, items in [(HERE, load(HERE/'freeze.json')['files_sha256']),
                        (ORIGINAL, load(HERE/'source-binding.json')['original_files']),
                        (OWNER, load(ORIGINAL/'source-binding.json')['owner_files'])]:
        for n, h in items.items():
            p, path = Path(n), base/n
            assert not p.is_absolute() and '..' not in p.parts and not path.is_symlink() and path.resolve().is_relative_to(base)
            assert sha(path) == h, n
    p = load(HERE/'protocol.json')
    assert p['version'] == VERSION and p['gate_counts'] == [1, 100, 10**6, 10**12, 10**18, 10**24]
    assert all(type(n) is int for n in p['gate_counts'])
    parent.cache_clear()
    parent()
    return p
