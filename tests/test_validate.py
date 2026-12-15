"""Regression tests for the shipped model's published numbers.

Runs offline against data/dataset.csv and fails if the headline skill moves, so a
change to the model, the weight or the dataset has to say so out loud. Skips when
the dataset is absent (a fork that removed it for licensing reasons, see docs/DATA.md).
"""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "data" / "dataset.csv"


def run(script):
    out = subprocess.run([sys.executable, script], cwd=ROOT, capture_output=True, text=True, timeout=180)
    if out.returncode != 0:
        raise AssertionError(f"{script} failed:\n{out.stdout}\n{out.stderr}")
    return out.stdout


def row(report, label):
    """Return (n, persistence, model, skill) for the region/overall ALL line."""
    for line in report.splitlines():
        parts = line.split()
        if parts and parts[0] == label and "ALL" in parts:
            nums = parts[parts.index("ALL") + 1:]
            return int(nums[0]), float(nums[1]), float(nums[2]), nums[3]
    raise AssertionError(f"no row for {label!r} in:\n{report}")


@unittest.skipUnless(DATASET.exists(), "data/dataset.csv not present")
class PublishedNumbersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run("validate.py")

    def test_global_weight(self):
        self.assertIn("global weight on persistence: 0.90", self.report)

    def test_site_days(self):
        n, _, _, _ = row(self.report, "overall")
        self.assertEqual(n, 21415)

    def test_regional_skill(self):
        _, _, _, india = row(self.report, "North")
        _, _, _, us = row(self.report, "United")
        _, _, _, overall = row(self.report, "overall")
        self.assertEqual(india, "+2.0%")
        self.assertEqual(us, "+7.5%")
        self.assertEqual(overall, "+4.3%")

    def test_one_site_below_persistence(self):
        m = re.search(r"does NOT beat persistence: (\[.*?\])", self.report, re.S)
        self.assertIsNotNone(m, self.report)
        self.assertEqual(m.group(1).count("("), 1)
        self.assertIn("S05", m.group(1))

    def test_case_study_runs(self):
        out = run("case_study_transport.py")
        self.assertIn("+2.9%", out)   # neighbour term pooled, North India
        self.assertIn("+6.1%", out)   # neighbour term pooled, United States


if __name__ == "__main__":
    unittest.main()
