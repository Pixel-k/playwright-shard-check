"""Black-box tests for files that actually reach merge-reports."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.test_shardcheck import BEGIN, END, blob


class MergeDirectoryTests(unittest.TestCase):
    def test_total_accepts_a_planned_slot_array_but_never_a_subset(self):
        blob(self.folder, "first.zip", 1)
        result = self.run_cli("--total", "[1,2]", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {"expected": 2, "issues": ["missing shard 2"]})
        self.assertEqual(self.run_cli("--total", "[2]").returncode, 2)

    def test_multiple_discovery_plans_are_explicit_and_checked_together(self):
        args = []
        for job in ("firefox", "webkit"):
            name = job + ".zip"
            plan = self.folder / (job + ".json")
            plan.write_text(
                json.dumps(
                    {
                        "version": 1,
                        "suites": {name: ["same.ts"]},
                        "projects": {name: [job]},
                        "tests": {name: [job]},
                    }
                )
            )
            self.report(name, "same.ts", job, job)
            args.extend(["--suite-plan", str(plan)])
        result = self.run_cli(*args, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"expected": 2, "issues": []})
        self.report("webkit.zip", "same.ts", "firefox", "firefox")
        self.assertEqual(self.run_cli(*args).returncode, 1)
        self.assertEqual(self.run_cli(*args, *args[:2]).returncode, 2)
        plan.write_text('{"version":1,"suites":{"b.zip":["other.ts"]}}')
        self.assertEqual(self.run_cli(*args).returncode, 2)
        plan.unlink()
        self.assertEqual(self.run_cli(*args).returncode, 2)

    def report(self, name, file, browser="chromium", key="id", shard=None):
        suite = {"location": {"file": file}, "entries": [{"testId": key}]}
        project = {
            "method": "onProject",
            "params": {"project": {"name": browser, "suites": [suite]}},
        }
        config = {"method": "onConfigure", "params": {"config": {}}}
        start = {"method": "onTestBegin", "params": {"testId": key, "result": {"id": "r"}}}
        finish = {
            "method": "onTestEnd",
            "params": {"test": {"testId": key}, "result": {"id": "r", "status": "skipped"}},
        }
        header = {"method": "onBlobReportMetadata", "params": {"version": 2}}
        if shard is not None:
            header["params"]["shard"] = {"current": shard, "total": 2}

        with zipfile.ZipFile(self.folder / name, "w") as z:
            z.writestr(
                "report.jsonl",
                "\n".join(
                    json.dumps(event)
                    for event in (header, config, project, BEGIN, start, finish, END)
                ),
            )

    def test_pin_numbered_projects_across_a_family_with_different_slots(self):
        self.report("first.zip", "a.ts", "setup", shard=1)
        self.report("second.zip", "b.ts", "wave-3-react", shard=2)
        args = ("--total", "2", "--expect-project", "setup", "--expect-project=wave-*-react")
        ok = self.run_cli(*args)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.report("second.zip", "b.ts", "wave-3-react-strict", shard=2)
        result = self.run_cli(*args, "--json")
        self.assertEqual(result.returncode, 1)
        self.assertIn("--expect-project", json.loads(result.stdout)["issues"][0])
        self.assertEqual(self.run_cli("--total", "2", "--strict").returncode, 0)
        self.assertEqual(self.run_cli(*args, "--expect-project", " ").returncode, 2)
        plan = self.folder / "plan.json"
        plan.write_text('{"version":1,"suites":{"a.zip":["a.ts"]}}')
        result = self.run_cli("--suite-plan", str(plan), "--expect-project=web")
        self.assertEqual(result.returncode, 2)

    def test_same_file_and_browser_can_be_split_by_id_without_hiding_a_swap(self):
        plan = self.folder / "plan.json"
        plan.write_text(
            json.dumps(
                {
                    "version": 1,
                    "suites": {"a.zip": ["ui.ts"], "b.zip": ["ui.ts"]},
                    "tests": {"a.zip": ["first"], "b.zip": ["second"]},
                }
            )
        )
        for left, right, code in (("first", "second", 0), ("second", "first", 1)):
            self.report("a.zip", "ui.ts", key=left)
            self.report("b.zip", "ui.ts", key=right)
            result = self.run_cli("--suite-plan", str(plan), "--json")
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(len(json.loads(result.stdout)["issues"]), 2 * code)

    def test_all_named_jobs_need_valid_independent_ids_when_opted_in(self):
        plan = self.folder / "suite-plan.json"
        suites = {"a.zip": ["a.ts"], "b.zip": ["b.ts"]}
        self.report("a.zip", "a.ts")
        self.report("b.zip", "b.ts")
        for values in (
            None,
            {},
            {"a.zip": ["id"]},
            {"a.zip": ["id"], "c.zip": ["id"]},
            *(
                {"a.zip": ["id"], "b.zip": bad}
                for bad in ([], [" "], ["x" * 513], ["id", "id"], [1])
            ),
        ):
            with self.subTest(values=values):
                plan.write_text(json.dumps({"version": 1, "suites": suites, "tests": values}))
                result = self.run_cli("--suite-plan", str(plan))
                self.assertEqual(result.returncode, 2, result.stderr)

    def test_named_ids_require_results_even_when_the_run_failed(self):
        self.report("a.zip", "a.ts")
        report = self.folder / "a.zip"
        with zipfile.ZipFile(report) as z:
            events = z.read("report.jsonl").splitlines()
        with zipfile.ZipFile(report, "w") as z:
            z.writestr("report.jsonl", b"\n".join(e for e in events if b"onTest" not in e))
        plan = self.folder / "plan.json"
        body = {"version": 1, "suites": {"a.zip": ["a.ts"]}}
        plan.write_text(json.dumps(body))
        args = ("--suite-plan", str(plan))
        self.assertEqual(self.run_cli(*args).returncode, 0)
        body["tests"] = {"a.zip": ["id"]}
        plan.write_text(json.dumps(body))
        result = self.run_cli(*args)
        self.assertEqual(result.returncode, 1)
        self.assertIn("without a result", result.stdout)

    def test_named_plan_detects_one_missing_test_in_a_present_file(self):
        self.report("a.zip", "a.ts")
        path = self.folder / "plan.json"
        args = ("--suite-plan", str(path))
        for tests, status in ((["id", "omitted"], 1), (["id"], 0), (["other"], 1)):
            with self.subTest(tests=tests):
                path.write_text(
                    json.dumps(
                        {"version": 1, "suites": {"a.zip": ["a.ts"]}, "tests": {"a.zip": tests}}
                    )
                )
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, status, result.stderr)
                if status:
                    self.assertIn("suite test IDs differ", result.stdout)
                    self.assertIn("1 missing", result.stdout)
                    self.assertNotIn("omitted", result.stdout)

    def test_bad_suite_plans_are_input_errors_even_with_valid_reports(self):
        self.report("a.zip", "a.ts")
        path = self.folder / "plan.json"
        args = ("--suite-plan", str(path))
        for body in (
            '{"version":1,"suites":{"a.zip":["b.ts"],"a.zip":["a.ts"]}}',
            '{"version":true,"suites":{"a.zip":["a.ts"]}}',
            '{"version":1,"suites":{"a.zip":[]} }',
            '{"version":1,"suites":{"a.zip":["a.ts"]},"project":{}}',
            '{"version":1,"suites":{"a.zip":["a.ts"]},"projects":{"b.zip":["pw"]}}',
            '{"version":1,"suites":{"./a.zip":["a.ts"]}}',
            r'{"version":1,"suites":{"a.zip":["d/a.ts","d\\a.ts"]}}',
        ):
            path.write_text(body)
            with self.subTest(body=body):
                self.assertEqual(self.run_cli(*args).returncode, 2)
        path.write_text('{"version":1,"suites":{"a.zip":["a.ts"]}}')
        for flags in (
            ("--total", "1"),
            ("--inventory", str(path)),
            ("--unsharded", "a.zip"),
            ("--unique-tests",),
        ):
            with self.subTest(flags=flags):
                self.assertEqual(self.run_cli(*args, *flags).returncode, 2)

    def test_named_suites_require_unsharded_v2_and_completed_test_declarations(self):
        path = self.folder / "plan.json"
        path.write_text('{"version":1,"suites":{"a.zip":["a.ts"]}}')
        args = ("--suite-plan", str(path))
        self.report("a.zip", "a.ts")
        archive = self.folder / "a.zip"
        with zipfile.ZipFile(archive) as z:
            original = z.read("report.jsonl")
        for before, after in (
            (b'"version": 2', b'"version": 1'),
            (b'"version": 2', b'"version": 2, "shard":{"current":1,"total":1}'),
            (b'"file": "a.ts"', b'"file": null'),
            (b'"entries": [{"testId": "id"}]', b'"entries":[]'),
            (b'"onTestEnd"', b'"onStdIO"'),
        ):
            with self.subTest(before=before, after=after):
                self.assertIn(before, original)
                with zipfile.ZipFile(archive, "w") as z:
                    z.writestr("report.jsonl", original.replace(before, after))
                self.assertEqual(self.run_cli(*args).returncode, 1)

    def test_equivalent_file_lists_require_distinct_project_pins(self):
        plan = self.folder / "plan.json"
        body = {"version": 1, "suites": {"a.zip": ["a.ts"], "b.zip": ["a.ts"]}}
        args = ("--suite-plan", str(plan))
        self.report("a.zip", "a.ts", "chromium")
        self.report("b.zip", "a.ts", "firefox")
        plan.write_text(json.dumps(body))
        self.assertEqual(self.run_cli(*args).returncode, 2)
        body["projects"] = {"a.zip": ["chromium"], "b.zip": ["firefox"]}
        plan.write_text(json.dumps(body))
        self.assertEqual(self.run_cli(*args).returncode, 0)
        self.report("b.zip", "a.ts", "chromium")
        bad = self.run_cli(*args)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("suite projects differ", bad.stdout)
        self.assertNotIn("chromium", bad.stdout)

    def test_suite_plan_checks_file_ownership_not_just_names_or_counts(self):
        plan = self.folder / "plan.json"
        plan.write_text(
            json.dumps({"version": 1, "suites": {"a.zip": ["spec/a.ts"], "b.zip": ["spec/b.ts"]}})
        )
        args = ("--suite-plan", str(plan), "--json")
        self.report("a.zip", r"spec\a.ts")
        self.report("b.zip", "spec/b.ts")
        good = self.run_cli(*args)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(json.loads(good.stdout), {"expected": 2, "issues": []})
        self.report("a.zip", "spec/b.ts")
        self.report("b.zip", "spec/a.ts")
        bad = self.run_cli(*args)
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(bad.stdout.count("suite files differ"), 2)
        self.assertNotIn("spec/", bad.stdout)
        (self.folder / "a.zip").rename(self.folder / "extra.zip")
        wrong = self.run_cli(*args)
        self.assertIn("missing named suite", wrong.stdout)
        self.assertIn("unexpected suite", wrong.stdout)

    def test_cli_rejects_unknown_or_missing_values_without_changing_the_gate(self):
        blob(self.folder, "one.zip", 1, 1)
        for args in (
            ("--tot", "1"),
            ("--total", "--json"),
            ("--total", "1", "--strict=false"),
            ("--total", "1", "--run-id", "--json"),
            ("--total", "1", "--workflow=plan.yml"),
            ("--total", "1", "other"),
            ("--total", "1", "--"),
            ("--total", "2", "--strict", "--version"),
            ("--total", "2", "--help"),
            ("-h", "--total", "2"),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args).returncode, 2)
        valid = self.run_cli("--json", "--total=1")
        self.assertEqual(json.loads(valid.stdout), {"expected": 1, "issues": []})
        self.assertIn("one of", self.run_cli("--help").stdout)

    def test_conflicting_gate_options_never_silently_replace_the_plan(self):
        blob(self.folder, "one.zip", 1, 1)
        for option, first, second in (
            ("--total", "3", "1"),
            ("--run-id", "old", "current"),
            ("--github-run", "91", "92"),
            ("--expect-config", "admin.ts", "user.ts"),
            ("--inventory", "old.json", "new.json"),
            ("--workflow", "old.yml", "new.yml"),
        ):
            flags = [] if option in ("--total", "--workflow") else ["--total", "1"]
            result = self.run_cli(*flags, option, first, f"{option}={second}", "--json")
            with self.subTest(option=option):
                self.assertEqual(result.returncode, 2)
                self.assertIn("conflicting", result.stderr)
                self.assertEqual(result.stdout, "")
        self.assertEqual(self.run_cli("--total", "1", "--total=1").returncode, 0)

    def test_expected_config_applies_to_numbered_reports_only(self):
        def config(value):
            return {"method": "onConfigure", "params": {"config": {"configFile": value}}}

        args = ("--total", "1", "--expect-config", "../app.ts", "--unsharded", "setup.zip")
        blob(self.folder, "setup.zip", None, None, [config("other.ts"), BEGIN, END])
        for recorded, status in (
            ("../app.ts", 0),
            (r"..\app.ts", 0),
            (None, 1),
            ("../gallery.ts", 1),
        ):
            blob(self.folder, "app.zip", 1, 1, [config(recorded), BEGIN, END])
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, status, result.stderr)
            if status:
                self.assertIn("--expect-config", result.stdout)
                self.assertNotIn("gallery.ts", result.stdout)
        self.assertEqual(self.run_cli("--total", "1", "--expect-config", " ").returncode, 2)

    def test_github_run_pin_rejects_wholly_stale_or_unidentified_set(self):
        args = ("--total", "1", "--github-run", "79", "--json")
        for url, status in (
            ("https://github.com/A/B/actions/runs/79/attempts/2", 0),
            ("https://github.com/A/B/actions/runs/790", 1),
            ("https://example.com/actions/runs/79", 1),
            (None, 1),
        ):
            metadata = {"ci": {"buildHref": url}}
            config = {"method": "onConfigure", "params": {"config": {"metadata": metadata}}}
            blob(self.folder, "one.zip", 1, 1, [config, BEGIN, END])
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, status, result.stderr)
            if status:
                self.assertIn("--github-run", result.stdout)
                self.assertNotIn("https", result.stdout)
        for invalid in ("", "0", "12a", " 79", "\uff17\uff19"):
            self.assertEqual(self.run_cli("--total", "1", "--github-run", invalid).returncode, 2)

    def test_blank_folder_never_defaults_to_current_directory(self):
        blob(self.folder, "stale.zip", 1, 1)
        for folder, status in (("", 2), ("  ", 2), (".", 0)):
            result = subprocess.run(
                [
                    sys.executable,
                    str((Path(__file__).resolve().parents[1] / "src/shardcheck.py")),
                    folder,
                    "--total",
                    "1",
                ],
                cwd=self.folder,
                capture_output=True,
                timeout=10,
            )
            self.assertEqual(result.returncode, status, result.stderr)

    def test_setup_cannot_supply_missing_numbered_test_or_bypass_run_check(self):
        def config(run):
            meta = {"ci": {"buildHref": f"https://github.com/org/repo/actions/runs/{run}"}}
            return {"method": "onConfigure", "params": {"config": {"metadata": meta}}}

        plan = self.folder / "plan.json"
        plan.write_text('{"version":1,"tests":["t"]}')
        blob(self.folder, "1.zip", 1, 1, [config(9), BEGIN, END])
        start = {"method": "onTestBegin", "params": {"testId": "t", "result": {"id": "r"}}}
        finish = {
            "method": "onTestEnd",
            "params": {"test": {"testId": "t"}, "result": {"id": "r", "status": "passed"}},
        }
        args = ("--total", "1", "--inventory", str(plan), "--unsharded", "setup.zip")
        for run, message in [(9, "missing test IDs"), (10, "mixed GitHub")]:
            blob(self.folder, "setup.zip", None, None, [config(run), BEGIN, start, finish, END])
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, 1)
            self.assertIn(message, result.stdout)

    def test_unsharded_report_is_required_validated_and_never_fills_a_slot(self):
        config = {"method": "onConfigure", "params": {"config": {}}}
        events = [config, BEGIN, END]
        blob(self.folder, "one.zip", 1, 1, events)
        args = ("--total", "1", "--unsharded", "setup.zip", "--json")
        self.assertEqual(self.run_cli(*args).returncode, 1)
        for invalid in ("*.zip", "../other.zip", "one.ZIP", "foo/bar.zip"):
            self.assertEqual(self.run_cli("--total", "1", "--unsharded", invalid).returncode, 2)
        blob(self.folder, "setup.zip", 1, 1, events)
        self.assertIn("expected unsharded", self.run_cli(*args).stdout)
        blob(self.folder, "setup.zip", None, None, events)
        self.assertEqual(self.run_cli(*args).returncode, 0)
        self.assertEqual(self.run_cli("--total", "1").returncode, 1)
        blob(self.folder, "setup.zip", None, None, events[:-1])
        self.assertIn("missing onEnd", self.run_cli(*args).stdout)
        blob(self.folder, "setup.zip", None, None, events)
        (self.folder / "one.zip").unlink()
        self.assertIn("missing shard 1", self.run_cli(*args).stdout)

    def test_strict_detects_mixed_github_runs_without_echoing_urls(self):
        def report(slot, url):
            config = {"metadata": {"ci": {"buildHref": url}}}
            blob(
                self.folder,
                f"{slot}.zip",
                slot,
                2,
                [{"method": "onConfigure", "params": {"config": config}}, BEGIN, END],
            )

        base = "https://github.com/private/team/actions/runs/"
        report(1, base + "123")
        report(2, base + "124")
        self.assertEqual(self.run_cli("--total", "2").returncode, 0)
        result = self.run_cli("--total", "2", "--strict")
        self.assertEqual(result.returncode, 1)
        self.assertIn("GitHub", result.stdout)
        self.assertNotIn("private", result.stdout)
        for value in (base + "123", base + "123/attempts/2", None, {}, "https://ci.example/job/1"):
            report(2, value)
            self.assertEqual(self.run_cli("--total", "2", "--strict").returncode, 0)

    def test_macos_sidecar_is_diagnosed_without_ignoring_real_dot_files(self):
        blob(self.folder, "cafe\u0301.zip", 1, 2)
        blob(self.folder, "._valid.zip", 2, 2)
        (self.folder / ".DS_Store").write_bytes(b"")
        self.assertEqual(self.run_cli("--total", "2").returncode, 0)
        (self.folder / "._copy.zip").write_bytes(b"\x00\x05\x16\x07" + bytes(32))
        result = self.run_cli("--total", "2", "--json")
        self.assertEqual(result.returncode, 1)
        self.assertIn("macOS", json.loads(result.stdout)["issues"][0])

    def test_unique_tests_reports_overlapping_slots_even_with_full_coverage(self):
        plan = self.folder / "plan.json"
        plan.write_text('{"version":1,"tests":["a","b"]}')
        flags = ("--total", "2", "--json", "--unique-tests")
        self.assertEqual(self.run_cli(*flags).returncode, 2)
        config = {"method": "onConfigure", "params": {"config": {}}}

        def write(slot, ids):
            events = [config, BEGIN]
            for n, key in enumerate(ids):
                result = {"id": str(n), "status": "passed"}
                events.append(
                    {"method": "onTestBegin", "params": {"testId": key, "result": result}}
                )
                events.append(
                    {"method": "onTestEnd", "params": {"test": {"testId": key}, "result": result}}
                )
            blob(self.folder, f"{slot}.zip", slot, 2, [*events, END])

        write(1, "aa")
        write(2, "bb")
        flags += ("--inventory", str(plan))
        self.assertEqual(self.run_cli(*flags).returncode, 0)
        write(2, "abb")
        result = self.run_cli(*flags)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            json.loads(result.stdout)["issues"], ["test IDs on multiple shards (1): 'a' on 1 and 2"]
        )
        plan.write_text('{"version":1,"tests":["a","b","c","d","e","f","g"]}')
        write(1, "abcdefg")
        write(2, "ggfedcba")
        result = self.run_cli(*flags)
        self.assertEqual(
            json.loads(result.stdout)["issues"],
            [
                "test IDs on multiple shards (7): 'a' on 1 and 2, 'b' on 1 and 2, 'c' on 1 and 2, 'd' on 1 and 2, 'e' on 1 and 2"
            ],
        )

    def test_inventory_counts_retries_and_shared_setup_once_but_rejects_selection_drift(self):
        plan = self.folder / "inventory.json"
        config = {"method": "onConfigure", "params": {"config": {}}}
        for slot in (1, 2):
            rows = [config, BEGIN]
            for n, (test_id, status) in enumerate(
                [("setup", "passed"), ("case", "failed"), ("case", "passed"), ("skip", "skipped")]
            ):
                result = {"id": str(n), "status": status}
                rows.extend(
                    [
                        {"method": "onTestBegin", "params": {"testId": test_id, "result": result}},
                        {
                            "method": "onTestEnd",
                            "params": {"test": {"testId": test_id}, "result": result},
                        },
                    ]
                )
            blob(self.folder, f"{slot}.zip", slot, 2, [*rows, END])
        args = ("--total", "2", "--inventory", str(plan), "--json")
        plan.write_text(json.dumps({"version": 1, "tests": ["setup", "case", "skip"]}))
        self.assertEqual(self.run_cli(*args).returncode, 0)
        plan.write_text(json.dumps({"version": 1, "tests": ["setup", "other", "skip"]}))
        changed = self.run_cli(*args)
        self.assertEqual(changed.returncode, 1)
        self.assertEqual(
            json.loads(changed.stdout)["issues"],
            ["missing test IDs (1): ['other']", "unexpected test IDs (1): ['case']"],
        )
        (self.folder / "2.zip").unlink()
        self.assertEqual(json.loads(self.run_cli(*args).stdout)["issues"], ["missing shard 2"])

    def test_invalid_inventory_never_counts_as_an_empty_plan(self):
        plan = self.folder / "plan.json"
        for raw in [
            "{}",
            '{"version":true,"tests":["a"]}',
            '{"version":1,"tests":[]}',
            '{"version":1,"tests":[null]}',
            '{"version":1,"tests":["a"],"tests":["b"]}',
        ]:
            plan.write_text(raw)
            r = self.run_cli("--inventory", str(plan), "--total", "1", "--json")
            self.assertEqual(r.returncode, 2, raw)
            self.assertEqual(r.stdout, "")
            self.assertIn("inventory", r.stderr)

    def test_inventory_catches_an_entirely_absent_test(self):
        config = {"method": "onConfigure", "params": {"config": {}}}
        blob(self.folder, "one.zip", 1, 1, [config, BEGIN, END])
        plan = self.folder / "plan.json"
        plan.write_text(json.dumps({"version": 1, "tests": ["never-ran"]}))
        self.assertEqual(self.run_cli("--total", "1", "--strict").returncode, 0)
        result = self.run_cli("--total", "1", "--inventory", str(plan), "--json")
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing test", json.loads(result.stdout)["issues"][0])
        self.assertIn("never-ran", result.stdout)

    def test_strict_compares_run_keys_without_needing_an_expected_key(self):
        def producer(slot, run):
            config = {"metadata": {} if run is None else {"shardcheckRun": run}}
            events = [{"method": "onConfigure", "params": {"config": config}}, BEGIN, END]
            blob(self.folder, f"{slot}.zip", slot, 2, events)

        producer(1, "private-first")
        for key in ("private-second", None):
            producer(2, key)
            r = self.run_cli("--total", "2", "--json", "--strict")
            self.assertEqual(r.returncode, 1)
            self.assertIn("inconsistent metadata.shardcheckRun", r.stdout)
            self.assertNotIn("private-", r.stdout)
            self.assertEqual(self.run_cli("--total", "2").returncode, 0)
        producer(2, "private-first")
        self.assertEqual(self.run_cli("--total", "2", "--strict").returncode, 0)

    def test_workflow_declines_matrix_overrides(self):
        workflow = self.folder / "job.yml"
        for key in ("include", "exclude"):
            with self.subTest(key=key):
                workflow.write_text(
                    "matrix:\n  shardIndex: [1, 2]\n  shardTotal: [2]\n"
                    f"  {key}:\n    - shardIndex: 2\n"
                )
                r = self.run_cli("--workflow", str(workflow))
                self.assertEqual(r.returncode, 2)
                self.assertIn("--total", r.stderr)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX named pipes")
    def test_workflow_named_pipe_never_waits_for_a_writer(self):
        fifo = self.folder / "workflow.yml"
        os.mkfifo(fifo)
        r = self.run_cli("--workflow", str(fifo))
        self.assertEqual(r.returncode, 2)
        self.assertIn("regular file", r.stderr)

    @unittest.skipUnless(os.name == "posix", "POSIX file types and filenames")
    def test_links_and_pipes_never_supply_reports_or_forge_log_lines(self):
        blob(self.folder, "one.zip", 1)
        os.mkfifo(self.folder / "pipe.zip")
        (self.folder / "alias\nwarning.zip").symlink_to("one.zip")
        (self.folder / "dangling.zip").symlink_to("absent")
        r = self.run_cli("--total", "2", "--json")
        self.assertEqual(r.returncode, 1)
        errors = json.loads(r.stdout)["issues"]
        self.assertEqual(len(errors), 4)
        self.assertIn("missing shard 2", errors)
        self.assertNotIn("\n", "".join(errors))
        self.assertIn("symlink", errors[0])
        self.assertIn("regular file", errors[2])

    def test_help_explains_how_to_resolve_a_missing_directory(self):
        result = self.run_cli("--total", "4", "--workflow", "bad.yml")
        self.assertEqual(result.returncode, 2)
        self.folder.rmdir()
        missing = self.run_cli("--total", "4", "--json")
        self.assertEqual(missing.returncode, 2)
        self.assertEqual(missing.stdout, "")
        self.assertIn("download", missing.stderr)

    def test_corrupt_and_uniquely_named_reports_are_all_accounted_for(self):
        blob(self.folder, "web 1.zip", 1)
        blob(self.folder, "web 2.zip", 2)
        (self.folder / "broken.zip").write_bytes(b"short")
        result = self.run_cli("--total", "2", "--json")
        self.assertEqual(result.returncode, 1)
        issues = json.loads(result.stdout)["issues"]
        self.assertEqual(len(issues), 1)
        self.assertIn("broken.zip", issues[0])

    def test_maximum_slot_count_and_stable_json_order(self):
        blob(self.folder, "last.zip", 1024, 1024)
        r = self.run_cli("--total", "1024", "--json")
        self.assertEqual(r.returncode, 1)
        issues = json.loads(r.stdout)["issues"]
        self.assertEqual(len(issues), 1023)
        self.assertEqual(issues[-1], "missing shard 1023")

    def test_workflow_cannot_combine_unrelated_jobs(self):
        workflow = self.folder / "test.yml"
        workflow.write_text("a:\n  shardIndex: [1]\nb:\n  shardTotal: [1]\n")
        result = self.run_cli("--workflow", str(workflow))
        self.assertEqual(result.returncode, 2)
        self.assertIn("--total", result.stderr)

    def test_run_id_is_an_independent_requirement(self):
        config = {
            "method": "onConfigure",
            "params": {
                "config": {
                    "shard": {"current": 1, "total": 1},
                    "metadata": {"shardcheckRun": "123:2:web"},
                }
            },
        }
        blob(self.folder, "one.zip", 1, 1, [config, BEGIN, END])

        def run(key):
            return self.run_cli("--total", "1", "--run-id", key, "--json")

        self.assertEqual(run("123:2:web").returncode, 0)
        mismatch = run("123:1:web")
        self.assertEqual(mismatch.returncode, 1)
        self.assertIn("shardcheckRun", mismatch.stdout)
        self.assertNotIn("123:", mismatch.stdout)
        self.assertEqual(run("  ").returncode, 2)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="blob reports ")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def run_cli(self, *args):
        return subprocess.run(
            [
                sys.executable,
                str((Path(__file__).resolve().parents[1] / "src/shardcheck.py")),
                str(self.folder),
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_uppercase_zip_cannot_supply_a_missing_slot(self):
        blob(self.folder, "good.zip", 1)
        blob(self.folder, "ignored.ZIP", 2)
        result = self.run_cli("--total", "2", "--json")
        self.assertEqual(result.returncode, 1)
        issues = json.loads(result.stdout)["issues"]
        self.assertIn("missing shard 2", issues)
        self.assertIn("lowercase", issues[0])
