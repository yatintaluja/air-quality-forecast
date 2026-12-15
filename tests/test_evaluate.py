"""Regression tests for the validation code and the published numbers.

The dataset the published numbers were computed on is not redistributed (its
upstream terms do not allow it, see docs/DATA.md). Two layers of test:

- always: the code path, on the small synthetic sample shipped in data/sample/
- when present: the published numbers, on data/dataset_v3.csv rebuilt locally
  from source. A clone without that file skips those assertions instead of
  failing, and CI does the same.
"""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = "data/sample/dataset_sample.csv"
FULL = "data/dataset_v3.csv"


def run_evaluate(path=None):
    cmd = [sys.executable, "evaluate.py"] + ([path] if path else [])
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise AssertionError(f"evaluate.py failed:\n{out.stdout}\n{out.stderr}")
    return out.stdout


def mae_for(report, label):
    for line in report.splitlines():
        if label in line:
            m = re.search(r"MAE\s+([0-9.]+)", line)
            if m:
                return float(m.group(1))
    raise AssertionError(f"no MAE line for {label!r} in:\n{report}")


class SampleTest(unittest.TestCase):
    """Runs everywhere, no network, no redistributed data."""

    @classmethod
    def setUpClass(cls):
        cls.report = run_evaluate(SAMPLE)

    def test_reports_all_sections(self):
        self.assertIn("days:", self.report)
        self.assertIn("v3.1 (current)", self.report)
        self.assertIn("error decomposition", self.report)
        self.assertIn("LOYO", self.report)
        self.assertIn("no tested candidate beats it beyond noise", self.report)

    def test_v31_beats_persistence_on_sample(self):
        self.assertLess(mae_for(self.report, "v3.1 (current)"),
                        mae_for(self.report, "persistence (yesterday)"))


@unittest.skipUnless(os.path.exists(ROOT / FULL), "published dataset not rebuilt locally")
class PublishedNumbersTest(unittest.TestCase):
    """Only runs when the dataset has been rebuilt from source (docs/DATA.md)."""

    @classmethod
    def setUpClass(cls):
        cls.report = run_evaluate(FULL)

    def test_dataset_size(self):
        m = re.search(r"days:\s+(\d+)", self.report)
        self.assertIsNotNone(m, self.report)
        self.assertEqual(int(m.group(1)), 258)

    def test_v31_mae_in_published_range(self):
        v31 = mae_for(self.report, "v3.1 (current)")
        self.assertGreater(v31, 20.0)
        self.assertLess(v31, 30.0)

    def test_v31_beats_persistence(self):
        self.assertLess(mae_for(self.report, "v3.1 (current)"),
                        mae_for(self.report, "persistence (yesterday)"))


if __name__ == "__main__":
    unittest.main()
