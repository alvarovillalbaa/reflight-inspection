"""Corrected input capture/replay using unchanged original scientific code."""
import argparse
import sys
import record
kernel = record.original('kernel')
previous = sys.modules.get('kernel')
sys.modules['kernel'] = kernel
try:
    scientific = record.original('study')
finally:
    if previous is None:
        sys.modules.pop('kernel', None)
    else:
        sys.modules['kernel'] = previous

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    d, raw = scientific.run(p)
    path = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(path, d)
        with (record.HERE/'results/decisions.csv.gz').open('xb') as f:
            f.write(record.compress(raw))
    else:
        assert record.sha(path) == args.study_sha256 and record.load(path) == record.pack(d)
        assert record.tape(record.HERE/'results/decisions.csv.gz') == raw
    print(record.encoded({'status': 'PASS', 'study_sha256': record.sha(path), 'counts': d['counts']}).decode(), end='')
