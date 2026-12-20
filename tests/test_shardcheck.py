"""Build tiny metadata fixtures and exercise the checker without Node."""

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from shardcheck import check, matrix


def blob(folder, name, index, total=2, events=()):
    shard = {"current": index, "total": total}
    row = {"method": "onBlobReportMetadata", "params": {"shard": shard}}
    if index is None and total is None:
        row["params"] = {}
    with zipfile.ZipFile(folder / name, "w") as archive:
        archive.writestr("report.jsonl", "".join(json.dumps(r) + "\n" for r in (row, *events)))


CONFIG = {"method": "onConfigure", "params": {"config": {"shard": {"current": 1, "total": 1}}}}
BEGIN = {"method": "onBegin"}
END = {"method": "onEnd", "params": {"result": {"status": "failed"}}}


class ShardTests(unittest.TestCase):
    def test_library_rejects_invalid_plans_even_in_an_empty_directory(self):
        for total in (False, 0, -1, 1.0, 1025):
            with self.subTest(total=total), self.assertRaises(ValueError):
                check(self.path, total)
        with self.assertRaises(ValueError):
            check(self.path, 1, expected_run=" ")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)

    def cli(self, *options):
        return subprocess.run(
            [
                sys.executable,
                str((Path(__file__).resolve().parents[1] / "src/shardcheck.py")),
                str(self.path),
                *options,
            ],
            capture_output=True,
            text=True,
        )

    def test_cli(self):
        blob(self.path, "other.zip", 2)
        blob(self.path, "first.zip", 1)
        result = self.cli("--total", "2", "--json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"expected": 2, "issues": []})
        blob(self.path, "other.zip", 1)
        result = self.cli("--total", "2")
        self.assertEqual(result.returncode, 1)
        self.assertIn("duplicate shard 1", result.stdout)
        self.assertIn("missing shard 2", result.stdout)

    def test_bad_invocation(self):
        for number in ("0", "-2", "1025", "x"):
            self.assertEqual(self.cli("--total", number).returncode, 2)

    def test_empty(self):
        self.assertEqual(check(self.path, 2), ["missing shard 1", "missing shard 2"])

    def test_nested(self):
        (self.path / "one").mkdir()
        self.assertIn("nested directory", check(self.path, 1)[0])

    def test_bad_metadata(self):
        for i, n in [(False, 2), (True, 2), (1, 2.0), (3, 2), (0, 2), (1, 3)]:
            blob(self.path, "one.zip", i, n)
            self.assertEqual(len(check(self.path, 2)), 3)

    def test_broken_zip(self):
        (self.path / "wrong.zip").write_bytes(b"wrong")
        self.assertIn("wrong.zip", check(self.path, 1)[0])

    def test_invalid_headers(self):
        for row in (
            "{}",
            "[]",
            "x" * 70000,
            "invalid",
            '{"method":"onBlobReportMetadata","params":{}}',
        ):
            with zipfile.ZipFile(self.path / "a.zip", "w") as archive:
                archive.writestr("report.jsonl", row)
            self.assertIn("a.zip", check(self.path, 1)[0])

    def test_matrix(self):
        good = "  shardIndex: [1, 2]\n  shardTotal: [2]\n"
        self.assertEqual(matrix(good), 2)
        self.assertEqual(matrix(good.replace("shardIndex", "shard")), 2)
        for bad in (
            "  shard: [1, 2]\n" + good,
            "  shard: [1, 2]\n  shardTotal: [2]\n  exclude: []\n",
            good * 2,
            "",
            good.replace("[2]", "[4]"),
            good.replace("[1, 2]", "[1, 1]"),
            good.replace("[2]", "dynamic"),
        ):
            with self.assertRaises(ValueError):
                matrix(bad)

    def test_strict_rejects_header_only(self):
        blob(self.path, "cut.zip", 1, 1)
        result = self.cli("--total", "1", "--strict", "--json")
        self.assertEqual(result.returncode, 1)
        issues = json.loads(result.stdout)["issues"]
        self.assertIn("cut.zip", issues[0])
        self.assertIn("missing onConfigure", issues[0])

    def test_strict_distinguishes_truncation_from_failed_run(self):
        blob(self.path, "one.zip", 1, 1, [CONFIG, BEGIN])
        result = self.cli("--total", "1", "--strict")
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing onEnd", result.stdout)
        blob(self.path, "one.zip", 1, 1, [CONFIG, BEGIN, END])
        self.assertEqual(self.cli("--total", "1", "--strict").returncode, 0)

    def test_strict_detects_relabelled_header(self):
        blob(self.path, "two.zip", 2, 2, [CONFIG, BEGIN, END])
        result = self.cli("--total", "2", "--strict")
        self.assertIn("onConfigure shard differs", result.stdout)

    def test_strict_locates_invalid_event(self):
        for event in ({"method": None}, {}, [], {"method": "onBlobReportMetadata"}):
            blob(self.path, "one.zip", 1, 1, [CONFIG, BEGIN, event, END])
            result = self.cli("--total", "1", "--strict")
            self.assertEqual(result.returncode, 1)
            self.assertIn("line 4", result.stdout)

    def test_strict_requires_final_result(self):
        blob(self.path, "one.zip", 1, 1, [CONFIG, BEGIN, {"method": "onEnd"}])
        result = self.cli("--total", "1", "--strict")
        self.assertEqual(result.returncode, 1)
        self.assertIn("onEnd result", result.stdout)

    def test_blind_spot(self):
        # Headers alone pass even when no test events exist.
        blob(self.path, "run_a.zip", 1)
        blob(self.path, "run_b.zip", 2)
        self.assertEqual(check(self.path, 2), [])


if __name__ == "__main__":
    unittest.main()
