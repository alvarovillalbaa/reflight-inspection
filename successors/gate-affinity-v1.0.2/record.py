"""Complete record API over frozen mathematics and corrected integer inputs."""
from pathlib import Path
import hashlib
import importlib.util
HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent/'gate-affinity-v1'
ADAPTER = HERE.parent/'gate-affinity-v1.0.1'
s = importlib.util.spec_from_file_location('_gate_complete_common', ORIGINAL/'record.py')
common = importlib.util.module_from_spec(s)
s.loader.exec_module(common)
OWNER, PARENT, PINS = common.OWNER, common.PARENT, common.PINS
VERSION = 'ae07/gate-affinity/1.0.2'
sha, pack, encoded, digest, load, write = common.sha, common.pack, common.encoded, common.digest, common.load, common.write
compress, tape, module = common.compress, common.tape, common.module
arithmetic, parent, gaussian, old_decisions = common.arithmetic, common.parent, common.gaussian, common.old_decisions
ORIGINAL_PIN = '673c78ebc7fc251999177c4537a7c3b35c4ffe8957b10c63439aba947f7122e7'
ADAPTER_PIN = '9b0b46e96e8623f341eb1863386e3da3128be26b6bdf528dcd23953266b6dda8'

def original(name):
    return module('_gate_unchanged_'+name, ORIGINAL/(name+'.py'))

def checked(pin):
    assert sha(HERE/'freeze.json') == pin and sha(ORIGINAL/'freeze.json') == ORIGINAL_PIN and sha(ADAPTER/'freeze.json') == ADAPTER_PIN
    bindings = [(HERE, load(HERE/'freeze.json')['files_sha256']),
                (OWNER, load(ORIGINAL/'source-binding.json')['owner_files'])]
    bindings += [(OWNER/'successors'/directory, files) for directory, files in load(HERE/'source-binding.json')['predecessors'].items()]
    for base, files in bindings:
        for n, h in files.items():
            path, p = base/n, Path(n)
            assert not p.is_absolute() and '..' not in p.parts and not path.is_symlink() and path.resolve().is_relative_to(base)
            assert sha(path) == h, n
    p = load(HERE/'protocol.json')
    assert p['version'] == VERSION and p['gate_counts'] == [1, 100, 10**6, 10**12, 10**18, 10**24]
    assert all(type(n) is int for n in p['gate_counts'])
    parent.cache_clear()
    parent()
    return p
