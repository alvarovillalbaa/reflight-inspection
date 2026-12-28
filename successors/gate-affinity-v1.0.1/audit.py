"""Unchanged independent scientific audit over corrected exact integer inputs."""
import argparse
import record
scientific = record.original('audit')
verify = scientific.verify

if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    assert record.sha(record.HERE/'results/study.json') == args.study_sha256
    result = verify(record.load(record.HERE/'results/study.json'), record.tape(record.HERE/'results/decisions.csv.gz'), p)
    path = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(path, result)
    else:
        assert record.sha(path) == args.audit_sha256 and record.load(path) == result
    print(record.encoded(result).decode(), end='')
