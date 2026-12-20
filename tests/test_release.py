"""Test the exact archive interface used by release downloads."""

import hashlib
import posixpath
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from shardcheck import VERSION
from tests.test_shardcheck import blob


class ReleaseTests(unittest.TestCase):
    def test_affine_replay_uses_only_the_copilot_job(self):
        data = b"""jobs:
  mobile:
    matrix:
      shard: [1, 2]
  copilot-e2e-test:
    strategy:
      matrix:
        shardIndex: [1, 2, 3, 4, 5]
        shardTotal: [5]
  other:
    matrix:
      shard: [1, 2, 3]
"""
        scripts = Path(__file__).resolve().parents[1] / "scripts"
        with tempfile.TemporaryDirectory() as cache:
            (Path(cache) / "build-test.yml").write_bytes(data)
            with patch.object(sys, "path", [str(scripts), *sys.path]):
                import replay

            source = ("toeverything/AFFiNE", "", "build-test.yml", hashlib.sha256(data).hexdigest())
            self.assertEqual(replay.layout(source, Path(cache)), 5)

    def test_release_rebuilds_from_its_own_sources(self):
        from zipfile import ZipFile

        with tempfile.TemporaryDirectory(prefix="release QA ") as tmp:
            root = Path(tmp)
            build = Path(__file__).resolve().parents[1] / "build.py"
            source = f"playwright-shard-check-{VERSION}.zip"
            action = f"playwright-shard-check-action-{VERSION}.zip"
            cli = "playwright-shard-check.pyz"

            def package(script, dest):
                process = subprocess.run(
                    [sys.executable, script, "--release", dest],
                    cwd=root,
                    capture_output=True,
                    timeout=20,
                )
                self.assertEqual(process.returncode, 0, process.stderr)
                self.assertEqual(
                    {p.name for p in dest.iterdir()}, {source, cli, action, "SHA256SUMS"}
                )
                expected = "".join(
                    hashlib.sha256((dest / name).read_bytes()).hexdigest() + "  " + name + "\n"
                    for name in (cli, source, action)
                ).encode()
                self.assertEqual((dest / "SHA256SUMS").read_bytes(), expected)
                self.assertEqual(process.stdout, expected)
                return expected

            first = package(build, root / "initial")
            with ZipFile(root / "initial" / cli) as archive:
                self.assertEqual(
                    archive.read("LICENSE").decode(),
                    (build.parent / "LICENSE").read_text(encoding="utf-8"),
                )
            with ZipFile(root / "initial" / source) as archive:
                self.assertIsNone(archive.testzip())
                # Links must still work offline after a fresh source extraction.
                paths = set(archive.namelist())
                for doc in sorted(paths):
                    if not doc.endswith(".md"):
                        continue
                    for target in re.findall(r"\]\(([^)]+)\)", archive.read(doc).decode()):
                        path = target.partition("#")[0]
                        if not path or "://" in path:
                            continue
                        linked = posixpath.normpath(posixpath.join(posixpath.dirname(doc), path))
                        self.assertIn(linked, paths, f"Missing download target {doc} -> {target}")
                for name in (
                    "action.yml",
                    ".github/workflows/check.yml",
                    "tests/test_release.py",
                    "LICENSE",
                    "src/action.py",
                    "scripts/demo_native.py",
                    "docs/CLI.md",
                    "docs/README.md",
                    "README.md",
                ):
                    self.assertIn("playwright-shard-check/" + name, archive.namelist())
                archive.extractall(root)
            with ZipFile(root / "initial" / action) as archive:
                names = {
                    name.removeprefix("playwright-shard-check/") for name in archive.namelist()
                }
                self.assertEqual(
                    names,
                    {
                        "action.yml",
                        "LICENSE",
                        "src/action.py",
                        "src/shardcheck.py",
                        "src/blobcheck.py",
                        "src/inventory.py",
                    },
                )
                with ZipFile(root / "initial" / source) as full:
                    for name in archive.namelist():
                        self.assertEqual(archive.read(name), full.read(name))
            checkout = root / "playwright-shard-check"
            (checkout / "private.txt").write_text("outside release allowlist")
            (checkout / "untracked.py").write_text("untracked file")
            (checkout / "notes.md").write_text("not a release file")
            self.assertEqual(package(checkout / "build.py", root / "rebuilt"), first)

    def test_single_file(self):
        with tempfile.TemporaryDirectory(prefix="release path ") as tmp:
            root = Path(tmp)
            build = Path(__file__).resolve().parents[1] / "build.py"

            def run(*args):
                return subprocess.run(
                    [sys.executable, *args], cwd=root, capture_output=True, text=True, timeout=15
                )

            product = root / "playwright-shard-check.pyz"
            first = subprocess.run(
                [sys.executable, str(build), str(product)],
                cwd=root,
                capture_output=True,
                timeout=15,
            )
            self.assertEqual(first.returncode, 0, first.stderr)
            content = product.read_bytes()
            self.assertEqual(
                first.stdout,
                (hashlib.sha256(content).hexdigest() + "  " + product.name + "\n").encode(),
            )
            self.assertEqual(run(str(build), str(product)).returncode, 0)
            self.assertEqual(content, product.read_bytes())
            plan = root / "my plan.json"
            for forbidden in ("--shard=1/2", "--reporter=dot", "--list", "--last-failed"):
                result = run(str(product), "--discover", str(plan), "--", forbidden)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("selection arguments", result.stderr)
                self.assertFalse(plan.exists())
            plan.write_text("keep me")
            self.assertEqual(run(str(product), "--discover", str(plan)).returncode, 2)
            self.assertEqual(plan.read_text(), "keep me")
            reporter = root / "inventory.cjs"
            exported = run(str(product), "--export-reporter", str(reporter))
            self.assertEqual(exported.returncode, 0, exported.stderr)
            self.assertEqual(
                reporter.read_text(encoding="utf-8"),
                (Path(__file__).resolve().parents[1] / "src/inventory.cjs").read_text(
                    encoding="utf-8"
                ),
            )
            reporter.write_text("keep me")
            self.assertEqual(run(str(product), "--export-reporter", str(reporter)).returncode, 2)
            self.assertEqual(reporter.read_text(), "keep me")
            self.assertEqual(run(str(product), "--version").stdout.strip(), f"shardcheck {VERSION}")
            demo = run(str(product), "--demo")
            self.assertEqual(demo.returncode, 0, demo.stderr)
            self.assertIn("duplicate shard 1", demo.stdout)
            self.assertIn("missing onTestEnd", demo.stdout)
            self.assertIn("headers pass", demo.stdout)
            blob(root, "hello.zip", 1, 1)
            self.assertEqual(run(str(product), ".", "--total", "1").returncode, 0)
            self.assertEqual(run(str(product), ".", "--total", "2").returncode, 1)
            self.assertEqual(run(str(product), ".", "--total", "0").returncode, 2)
