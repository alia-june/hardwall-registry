"""R09 focused tests; independent of the retained prior tree."""
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import run_core_regression as runner


def summary(count, ending='OK'):
    return f'Ran {count} tests in 0.001s\n\n{ending}\n'


class AccountingTests(unittest.TestCase):
    def test_exact_count(self):
        self.assertEqual(runner.classify(0, summary(17), 17), (17, True))

    def test_zero(self):
        self.assertEqual(runner.classify(0, summary(0), 17), (0, False))

    def test_under_and_over(self):
        for count in (16, 18):
            with self.subTest(count=count):
                self.assertEqual(runner.classify(0, summary(count), 17), (count, False))

    def test_duplicate(self):
        self.assertEqual(runner.classify(0, summary(17) * 2, 17), (0, False))

    def test_missing_footer(self):
        self.assertFalse(runner.classify(0, 'Ran 17 tests in 0.001s\n', 17)[1])

    def test_nonzero_exit(self):
        self.assertFalse(runner.classify(1, summary(17), 17)[1])

    def test_failed_skipped_expected_failure(self):
        for end in ('FAILED (failures=1)', 'OK (skipped=1)', 'OK (expected failures=1)', 'OK (unexpected successes=1)'):
            with self.subTest(end=end):
                self.assertFalse(runner.classify(0, summary(17, end), 17)[1])

    def test_stdout_not_evidence(self):
        fake = subprocess.CompletedProcess([], 0, summary(17).encode(), b'')
        with patch.object(runner.subprocess, 'run', return_value=fake):
            self.assertFalse(runner.run_suite(pathlib.Path('.'), '-B', ('fixture', 'x.py', 17))['passed'])

    def test_timeout_never_credited(self):
        exc = subprocess.TimeoutExpired([], 1, output=b'partial', stderr=summary(17).encode())
        with patch.object(runner.subprocess, 'run', side_effect=exc):
            r = runner.run_suite(pathlib.Path('.'), '-B', ('fixture', 'x.py', 17))
        self.assertEqual((r['status'], r['test_methods'], r['passed']), ('TIMEOUT', 0, False))

    def test_start_failure(self):
        with patch.object(runner.subprocess, 'run', side_effect=FileNotFoundError):
            r = runner.run_suite(pathlib.Path('.'), '-B', ('fixture', 'x.py', 17))
        self.assertEqual((r['status'], r['passed']), ('START_FAILURE', False))

    def test_real_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'fixture.py').write_text('import unittest\nclass T(unittest.TestCase):\n def test_one(self): self.assertTrue(True)\nif __name__ == "__main__": unittest.main()\n')
            for mode in runner.MODES:
                with self.subTest(mode=mode):
                    r = runner.run_suite(root, mode, ('fixture', 'fixture.py', 1))
                    self.assertEqual((r['test_methods'], r['passed']), (1, True))
                    self.assertFalse(runner.run_suite(root, mode, ('fixture', 'fixture.py', 2))['passed'])

    def test_real_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'fixture.py').write_text('import time\ntime.sleep(5)\n')
            r = runner.run_suite(root, '-B', ('fixture', 'fixture.py', 1), timeout=0.1)
            self.assertEqual((r['status'], r['passed']), ('TIMEOUT', False))

    def test_contract_counts(self):
        self.assertEqual(len(runner.SUITES), 7)
        self.assertEqual(sum(s[2] for s in runner.SUITES), 129)
        self.assertEqual(len(runner.MODES), 2)

    def test_complete_report_after_failure(self):
        good = dict(passed=True)
        bad = dict(passed=False)
        with patch.object(runner, 'run_suite', side_effect=[bad] + [good] * 13) as invoke:
            report = runner.run_all()
        self.assertEqual(invoke.call_count, 14)
        self.assertEqual(len(report), 14)
        self.assertEqual(sum(r['passed'] for r in report), 13)


if __name__ == '__main__':
    unittest.main(verbosity=2)
