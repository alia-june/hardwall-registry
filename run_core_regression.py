"""Run the pinned active core suites; report only exact completed counts.

Trusted reviewed test code, not a sandbox or independent attestation.
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT_DIRECTORY = pathlib.Path(__file__).resolve().parent
SUITES = (
    ('R01', 'prior/prior/prior/prior/prior/prior/prior/prior/repaired/r02/baseline/test_registry.py', 17),
    ('R02', 'prior/prior/prior/prior/prior/prior/prior/prior/repaired/r02/test_historical.py', 16),
    ('R03', 'prior/prior/prior/prior/prior/prior/prior/prior/repaired/test_relationships.py', 30),
    ('R03-repair', 'prior/prior/prior/prior/prior/prior/prior/prior/test_repair.py', 9),
    ('R04', 'prior/prior/prior/test_capability_registry.py', 17),
    ('R05', 'prior/prior/test_subsystem_registry.py', 14),
    ('R06', 'prior/test_decision_registry.py', 26),
)
MODES = ('-B', '-OB')
SUMMARY = re.compile(r'^Ran ([0-9]{1,6}) tests? in [0-9.]+s$', re.MULTILINE)


def as_text(value):
    return value.decode('utf-8', 'replace') if isinstance(value, bytes) else value or ''


def classify(exit_code, stderr, expected):
    """Require the ordinary unittest completion footer, not arbitrary stdout."""
    matches = SUMMARY.findall(stderr)
    count = int(matches[0]) if len(matches) == 1 else 0
    footer = re.search(r'^Ran [0-9]{1,6} tests? in [0-9.]+s\n\s*OK\s*\Z', stderr, re.MULTILINE)
    passed = exit_code == 0 and len(matches) == 1 and count == expected and footer is not None
    return count, passed


def run_suite(root, mode, suite, timeout=30):
    label, relative, expected = suite
    source = root / relative
    receipt = dict(mode=mode, suite=label, expected_methods=expected,
                   exit_code=None, test_methods=0, stdout='', stderr='',
                   passed=False, status='NOT_COMPLETED')
    try:
        run = subprocess.run([sys.executable, mode, source.name], cwd=source.parent,
                             capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        receipt.update(status='TIMEOUT', stdout=as_text(exc.stdout), stderr=as_text(exc.stderr))
        return receipt
    except OSError:
        receipt['status'] = 'START_FAILURE'
        return receipt
    stderr, stdout = as_text(run.stderr), as_text(run.stdout)
    count, passed = classify(run.returncode, stderr, expected)
    receipt.update(exit_code=run.returncode, test_methods=count, stdout=stdout,
                   stderr=stderr, passed=passed,
                   status='MATCHED' if passed else 'UNEXPECTED_RESULT')
    return receipt


def run_all(root=ROOT_DIRECTORY):
    return [run_suite(root, mode, suite) for mode in MODES for suite in SUITES]


def main():
    results = run_all()
    print(json.dumps(results, indent=2, sort_keys=True))
    return 0 if len(results) == len(MODES) * len(SUITES) and all(r['passed'] for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
