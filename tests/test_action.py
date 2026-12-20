"""Exercise the composite action's process and Actions environment files locally."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_shardcheck import blob


class ActionTests(unittest.TestCase):
    def test_planner_array_requires_the_full_set_even_on_a_partial_rerun(self):
        blob(self.root, "first.zip", 1, 3)
        blob(self.root, "last.zip", 3, 3)
        result = self.invoke(SHARD_TOTAL="[1, 3, 2]", SHARD_WARN="true")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Missing shard 2", self.summary.read_text())
        self.assertIn("issue-count=1", self.output.read_text())
        self.output.unlink()
        for bad in ("[]", "[1,3]", "[1,1]", "[true]", "[1.0]", "[1,[2]]"):
            with self.subTest(bad=bad):
                result = self.invoke(SHARD_TOTAL=bad, SHARD_WARN="true")
                self.assertEqual(result.returncode, 2)
                self.assertFalse(self.output.exists())

    def test_project_input_enables_v2_validation_and_summary_without_leaking_names(self):
        blob(self.root, "1.zip", 1, 1)
        result = self.invoke(
            SHARD_TOTAL="1", SHARD_EXPECT_PROJECT="private-*\nsetup", SHARD_WARN="true"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("complete=false", self.output.read_text())
        self.assertIn("--expect-project requires blob version 2", result.stdout)
        self.assertIn("project names", self.summary.read_text())
        self.assertNotIn("private", self.summary.read_text())

    def test_multiline_suite_plan_requires_every_listed_plan(self):
        left, right = (self.root / name for name in ("first plan.json", "second.json"))
        left.write_text('{"version":1,"suites":{"a.zip":["a.ts"]}}')
        right.write_text('{"version":1,"suites":{"b.zip":["b.ts"]}}')
        args = dict(SHARD_TOTAL="", SHARD_SUITE_PLAN=f"{left}\r\n{right}\n", SHARD_WARN="true")
        result = self.invoke(**args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2 expected named suites", self.summary.read_text())
        self.assertIn("issue-count=2", self.output.read_text())
        self.output.unlink()
        right.unlink()
        self.assertEqual(self.invoke(**args).returncode, 2)
        self.assertFalse(self.output.exists())

    def test_bad_total_is_an_input_error_without_echoing_the_raw_value(self):
        result = self.invoke(SHARD_TOTAL="private##[warning]value", SHARD_WARN="true")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.output.exists())
        self.assertIn("::error::", result.stdout)
        self.assertNotIn("private", result.stderr)
        for text in (self.summary.read_text(), result.stdout):
            self.assertIn("total", text)
            self.assertIn("1024", text)
            self.assertNotIn("private", text)

    def test_large_missing_sets_have_bounded_action_annotations(self):
        result = self.invoke(SHARD_TOTAL="1024", SHARD_WARN="true")
        annotation = result.stdout.splitlines()[-1]
        self.assertIn("1016 more", annotation)
        self.assertLess(len(annotation), 240)
        self.assertIn("issue-count=1024", self.output.read_text())

    def test_out_of_range_plan_and_bad_warning_name_use_action_input_names(self):
        for overrides, key in (
            ({"SHARD_TOTAL": "1025"}, "total"),
            ({"SHARD_WARN": "off"}, "warn-only"),
        ):
            with self.subTest(key=key):
                result = self.invoke(**overrides)
                self.assertEqual(result.returncode, 2)
                self.assertIn(key, result.stdout)
                self.assertIn(key, self.summary.read_text())
                self.assertFalse(self.output.exists())
                self.summary.unlink()

    def test_summary_names_the_checks_that_actually_ran(self):
        for extra, mode in (
            ({}, "Shard headers"),
            ({"SHARD_STRICT": "true"}, "Strict events"),
            ({"SHARD_RUN": "private-key"}, "Strict events, producer key"),
        ):
            self.invoke(**extra)
            report = self.summary.read_text()
            self.assertIn(mode, report)
            self.assertNotIn("private-key", report)
            self.assertIn("2 expected", report)
            self.assertIn("2 issues", report)
            self.summary.unlink()

    def test_wrong_slots_are_visible_in_annotations_and_summary_without_zip_names(self):
        blob(self.root, "one.zip", 1)
        blob(self.root, "##[error]private.zip", 1)
        for warn, level, status in (("true", "warning", 0), ("false", "error", 1)):
            result = self.invoke(SHARD_WARN=warn)
            self.assertEqual(result.returncode, status, result.stderr)
            self.assertEqual(
                self.output.read_text().splitlines(), ["complete=false", "issue-count=2"]
            )
            self.assertNotIn("##[error]", result.stdout)
            annotation = next(
                line for line in result.stdout.splitlines() if line.startswith(f"::{level}::")
            )
            for text in (annotation, self.summary.read_text()):
                self.assertIn("Missing shard 2", text)
                self.assertIn("Duplicate shard 1", text)
                self.assertNotIn("private", text)
            self.assertIn(
                "Warning only" if warn == "true" else "Blocking", self.summary.read_text()
            )
            self.output.unlink()
            self.summary.unlink()

    def test_named_suites_need_a_plan_and_warning_mode_preserves_issues(self):
        plan = self.root / "suite-plan.json"
        plan.write_text('{"version":1,"suites":{"one.zip":["spec.ts"]}}')
        args = {"SHARD_SUITE_PLAN": str(plan), "SHARD_TOTAL": ""}
        result = self.invoke(**args, SHARD_WARN="true")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("missing named suite", result.stdout)
        self.assertEqual(self.output.read_text().splitlines(), ["complete=false", "issue-count=1"])
        self.assertIn("named", self.summary.read_text())
        for text in (self.summary.read_text(), result.stdout.splitlines()[-1]):
            self.assertIn("Missing named suites (1)", text)
            self.assertNotIn("one.zip", text)
        self.assertEqual(self.invoke(**args).returncode, 1)
        self.assertEqual(self.invoke(SHARD_SUITE_PLAN=str(plan), SHARD_WARN="true").returncode, 2)
        self.assertEqual(self.invoke(SHARD_TOTAL="", SHARD_WARN="true").returncode, 2)
        plan.write_text('{"version":1,"suites":{}}')
        self.assertEqual(self.invoke(**args, SHARD_WARN="true").returncode, 2)

    def test_run_and_config_checks_fail_closed_without_echoing_metadata(self):
        meta = {"ci": {"buildHref": "https://github.com/a/b/actions/runs/72"}}
        config = {"configFile": "app.ts", "metadata": meta}
        event = {"method": "onConfigure", "params": {"config": config}}
        end = {"method": "onEnd", "params": {"result": {"status": "passed"}}}
        blob(self.root, "one.zip", 1, 1, [event, {"method": "onBegin"}, end])
        for run, name, status in (("72", "app.ts", 0), ("73", "app.ts", 1), ("72", "demo.ts", 1)):
            result = self.invoke(SHARD_TOTAL="1", SHARD_GITHUB_RUN=run, SHARD_EXPECT_CONFIG=name)
            self.assertEqual(result.returncode, status, result.stderr)
            self.assertNotIn("app.ts", self.summary.read_text())
        self.assertEqual(self.invoke(SHARD_WARN="true", SHARD_GITHUB_RUN="bad").returncode, 2)

    @unittest.skipUnless(os.name == "posix", "requires POSIX read permissions")
    def test_warning_mode_cannot_mask_unreadable_input(self):
        blob(self.root, "one.zip", 1)
        report = self.root / "one.zip"
        report.chmod(0)
        self.addCleanup(report.chmod, 0o600)
        if os.access(report, os.R_OK):
            self.skipTest("user can still read the file")
        result = self.invoke(SHARD_WARN="true")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.output.exists())

    def test_action_requires_each_unsharded_report(self):
        events = [
            {"method": "onConfigure", "params": {"config": {}}},
            {"method": "onBegin"},
            {"method": "onEnd", "params": {"result": {"status": "passed"}}},
        ]
        blob(self.root, "one.zip", 1, 1, events)
        blob(self.root, "setup.zip", None, None, events)
        options = dict(SHARD_TOTAL="1", SHARD_UNSHARDED="setup.zip\nother.zip\n")
        result = self.invoke(**options)
        self.assertIn("missing unsharded", result.stdout)
        for text in (self.summary.read_text(), result.stdout.splitlines()[-1]):
            self.assertIn("Missing unsharded reports (1)", text)
            self.assertNotIn("other.zip", text)
        blob(self.root, "other.zip", None, None, events)
        self.assertEqual(self.invoke(**options).returncode, 0)
        self.assertIn("2 unsharded", self.summary.read_text())
        self.assertEqual(self.invoke(SHARD_UNSHARDED="*.zip", SHARD_WARN="true").returncode, 2)

    def test_unique_tests_requires_an_inventory_even_in_warning_mode(self):
        r = self.invoke(SHARD_UNIQUE_TESTS="true", SHARD_WARN="true")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--inventory", r.stderr)

    def test_inventory_opt_in_and_bad_plan_in_warning_mode(self):
        config = {"method": "onConfigure", "params": {"config": {}}}
        end = {"method": "onEnd", "params": {"result": {"status": "passed"}}}
        blob(self.root, "one.zip", 1, 1, [config, {"method": "onBegin"}, end])
        plan = self.root / "test plan.json"
        plan.write_text('{"version":1,"tests":["private-one","private-two"]}')
        r = self.invoke(SHARD_TOTAL="1", SHARD_INVENTORY=str(plan))
        self.assertEqual(r.returncode, 1)
        self.assertIn("missing test", r.stdout)
        self.assertIn("filters", self.summary.read_text())
        for text in (self.summary.read_text(), r.stdout.splitlines()[-1]):
            self.assertIn("Missing test IDs (2)", text)
            self.assertNotIn("private-", text)
        self.assertIn("issue-count=1", self.output.read_text())
        self.assertIn("complete=false", self.output.read_text())
        plan.write_text("{}")
        r = self.invoke(SHARD_TOTAL="1", SHARD_INVENTORY=str(plan), SHARD_WARN="true")
        self.assertEqual(r.returncode, 2)

    def test_warning_keeps_partial_report_but_never_hides_input_error(self):
        blob(self.root, "##[warning]sample.zip", 1)
        self.assertEqual(self.invoke(SHARD_STRICT="true").returncode, 1)
        r = self.invoke(SHARD_WARN="true")
        self.assertEqual(r.returncode, 0)
        self.assertIn("::warning::", r.stdout)
        self.assertIn("complete=false", self.output.read_text())
        self.assertNotIn("sample.zip", self.summary.read_text())
        self.assertEqual(self.invoke(SHARD_WARN="true", SHARD_TOTAL="0").returncode, 2)
        self.assertEqual(self.invoke(SHARD_WARN="yes").returncode, 2)

    def test_metadata_match_required_when_run_id_present(self):
        blob(self.root, "one.zip", 1, 1)
        result = self.invoke(SHARD_TOTAL="1", SHARD_RUN="build/10")
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing onConfigure", result.stdout)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="action input ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "outputs"
        self.summary = self.root / "summary"

    def invoke(self, **overrides):
        env = dict(
            os.environ,
            GITHUB_OUTPUT=str(self.output),
            GITHUB_STEP_SUMMARY=str(self.summary),
            SHARD_FOLDER=str(self.root),
            SHARD_TOTAL="2",
            SHARD_STRICT="false",
            SHARD_WARN="false",
            SHARD_RUN="",
            SHARD_INVENTORY="",
            SHARD_UNIQUE_TESTS="false",
            SHARD_UNSHARDED="",
            SHARD_SUITE_PLAN="",
            SHARD_GITHUB_RUN="",
            SHARD_EXPECT_CONFIG="",
        )
        env.update(overrides)
        return subprocess.run(
            [
                sys.executable,
                "-E",
                "-S",
                str((Path(__file__).resolve().parents[1] / "src/action.py")),
            ],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_outputs_and_summary(self):
        blob(self.root, "1.zip", 1)
        blob(self.root, "2.zip", 2)
        r = self.invoke()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.output.read_text().splitlines(), ["complete=true", "issue-count=0"])
        self.assertIn("2 expected", self.summary.read_text())
