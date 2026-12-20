"""Check what new users see when running the offline demo."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class DemoTests(unittest.TestCase):
    def test_equal_pass_counts_can_hide_a_missing_shard(self):
        checker = Path(__file__).resolve().parents[1] / "src/shardcheck.py"
        with tempfile.TemporaryDirectory() as temp:
            demo = subprocess.run(
                [sys.executable, checker, "--demo"],
                cwd=temp,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(demo.returncode, 0, demo.stderr)
            self.assertEqual(list(Path(temp).iterdir()), [])
        self.assertIn("synthetic", demo.stdout.lower())
        self.assertRegex(demo.stdout, r"Intact\s+2\s+28\s+28\s+PASS")
        self.assertRegex(demo.stdout, r"Renamed copy\s+2\s+28\s+14\s+FAIL")
        self.assertIn("duplicate shard 1", demo.stdout)
        self.assertIn("missing shard 2", demo.stdout)
