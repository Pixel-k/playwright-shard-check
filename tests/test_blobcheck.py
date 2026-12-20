"""Exercise the public reader with compact Playwright-shaped ZIPs."""

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from blobcheck import read_report, read_slot

SHARD = {"current": 1, "total": 2}
HEADER = {"method": "onBlobReportMetadata", "params": {"shard": SHARD, "version": 2}}
CONFIG = {
    "method": "onConfigure",
    "params": {"config": {"shard": SHARD, "metadata": {"shardcheckRun": "run-a"}}},
}
BEGIN = {"method": "onBegin"}
END = {"method": "onEnd", "params": {"result": {"status": "passed"}}}


def project_with(*keys):
    suite = {"entries": [{"testId": key} for key in keys]}
    return {"method": "onProject", "params": {"project": {"suites": [suite]}}}


class BlobTests(unittest.TestCase):
    def test_project_guard_checks_every_project_even_on_failed_runs(self):
        failed = {"method": "onEnd", "params": {"result": {"status": "failed"}}}
        first = project_with("a")
        first["params"]["project"]["name"] = "wave-3-react"
        second = project_with("b")
        second["params"]["project"]["name"] = "wave-6-react"
        expected = ("wave-*-react",)
        path = self.report(HEADER, CONFIG, first, second, BEGIN, failed)
        self.assertEqual(read_report(path, 2, expected_projects=expected)[0], 1)

        second["params"]["project"]["name"] = "wave-6-react-strict"
        path = self.report(HEADER, CONFIG, first, second, BEGIN, failed)
        self.assertEqual(read_slot(path, 2, True), 1)
        with self.assertRaisesRegex(ValueError, "line 4: missing or mismatched --expect-project"):
            read_report(path, 2, expected_projects=expected)

    def test_project_patterns_are_case_sensitive_with_only_star_as_wildcard(self):
        failed = {"method": "onEnd", "params": {"result": {"status": "failed"}}}
        expected = ("setup", "[a]?-Chrome*")
        setup = project_with("login")
        setup["params"]["project"]["name"] = "setup"
        for name in ("[a]?-Chrome", "[a]?-Chrome 2", "ab-Chrome", "[a]?-chrome"):
            with self.subTest(name=name):
                browser = project_with("page")
                browser["params"]["project"]["name"] = name
                path = self.report(HEADER, CONFIG, setup, browser, BEGIN, failed)
                if name.startswith("[a]?-Chrome"):
                    self.assertEqual(read_report(path, 2, expected_projects=expected)[0], 1)
                else:
                    with self.assertRaisesRegex(ValueError, "mismatched --expect-project"):
                        read_report(path, 2, expected_projects=expected)

    def test_project_guard_allows_empty_shards_but_rejects_unnamed_tests(self):
        for projects in ((), (project_with(),)):
            path = self.report(HEADER, CONFIG, *projects, BEGIN, END)
            self.assertEqual(read_report(path, 2, expected_projects=("ui",))[0], 1)

        for name in (None, "  ", 5):
            with self.subTest(name=name):
                project = project_with("declared")
                project["params"]["project"]["name"] = name
                path = self.report(HEADER, CONFIG, project, BEGIN, END)
                with self.assertRaisesRegex(ValueError, "missing or mismatched --expect-project"):
                    read_report(path, 2, expected_projects=("*",))

    def test_project_guard_requires_v2_declarations(self):
        for params in ({"shard": SHARD}, {"shard": SHARD, "version": 1}):
            path = self.report({**HEADER, "params": params}, CONFIG, BEGIN, END)
            self.assertEqual(read_slot(path, 2, True), 1)
            with self.assertRaisesRegex(ValueError, "--expect-project requires blob version 2"):
                read_report(path, 2, expected_projects=("ui",))

    def test_compact_attempt_identifiers_and_numbers_still_need_valid_json(self):
        key = "a" * 20 + "-" + "b" * 20
        rid = "c" * 32
        start = {
            "method": "onTestBegin",
            "params": {
                "testId": key,
                "result": {
                    "id": rid,
                    "retry": 0,
                    "workerIndex": 0,
                    "parallelIndex": 0,
                    "startTime": 1797675890986,
                },
            },
        }
        finish = {
            "method": "onTestEnd",
            "params": {
                "test": {
                    "testId": key,
                    "expectedStatus": "passed",
                    "timeout": 30000,
                    "annotations": [],
                },
                "result": {"id": rid, "duration": 21331, "status": "passed", "errors": []},
            },
        }
        a, b = [json.dumps(x, separators=(",", ":")).encode() for x in (start, finish)]
        before = (HEADER, CONFIG, project_with(key), BEGIN)
        for duration in (b"0", b"21331", b"0.25", b"1234567890123456"):
            self.assertEqual(
                read_slot(self.report(*before, a, b.replace(b"21331", duration), END), 2, True), 1
            )
        for x, y, reason in (
            (a.replace(b'"retry":0', b'"retry":00'), b, "invalid JSON"),
            (a, b.replace(b"21331", b"01"), "invalid JSON"),
            (a, b.replace(b"21331", b'1,"duration":1'), "invalid JSON"),
            (a, b.replace(b"21331", b"NaN"), "invalid JSON"),
            (a, b.replace(rid.encode(), b"d" * 32), "without matching"),
            (a, b.replace(key.encode(), b"e" * 20 + b"-" + b"b" * 20), "without matching"),
        ):
            with self.assertRaisesRegex(ValueError, reason):
                read_slot(self.report(*before, x, y, END), 2, True)

    def test_header_size_includes_the_delimiter_across_buffer_boundaries(self):
        raw = json.dumps(HEADER).encode()
        for size in (4095, 4096, 4097, 65536, 65537):
            path = self.report(raw.ljust(size - 1), CONFIG, BEGIN, END)
            for strict in (False, True):
                with self.subTest(size=size, strict=strict):
                    if size > 65536:
                        with self.assertRaisesRegex(ValueError, "metadata exceeds"):
                            read_slot(path, 2, strict)
                    else:
                        self.assertEqual(read_slot(path, 2, strict), 1)

    def test_strict_fails_closed_on_unrecognized_blob_versions(self):
        for version in (3, -1, True, "2", 2.0, None):
            header = {**HEADER, "params": {"version": version, "shard": SHARD}}
            path = self.report(header, CONFIG, BEGIN, END)
            self.assertEqual(read_slot(path, 2), 1)
            with self.assertRaisesRegex(ValueError, "unsupported blob version"):
                read_slot(path, 2, True)

    def test_duplicate_declarations_are_not_two_results(self):
        for projects in ((project_with("t", "t"),), (project_with("t"), project_with("t"))):
            failed = {"method": "onEnd", "params": {"result": {"status": "failed"}}}
            path = self.report(HEADER, CONFIG, *projects, BEGIN, failed)
            with self.assertRaisesRegex(ValueError, "duplicate declared test"):
                read_slot(path, 2, True)

    def test_rejects_additional_jsonl_streams_that_native_merge_will_count(self):
        for name in ("extra.jsonl", "resources/another.jsonl"):
            path = self.report(HEADER, CONFIG, BEGIN, END)
            with zipfile.ZipFile(path, "a") as archive:
                archive.writestr(name, archive.read("report.jsonl"))
            for strict in (False, True):
                with (
                    self.subTest(name=name, strict=strict),
                    self.assertRaisesRegex(ValueError, "report.jsonl"),
                ):
                    read_slot(path, 2, strict)

    def test_interleaved_compact_steps_cannot_outlive_their_attempt(self):
        keys = [f"{i:020x}-{i:020x}" for i in range(12)]

        def row(method, i):
            rid = f"{i:032x}"
            params = {
                "onTestBegin": dict(testId=keys[i], result=dict(id=rid)),
                "onTestEnd": dict(test=dict(testId=keys[i]), result=dict(id=rid, status="passed")),
                "onStepEnd": dict(testId=keys[i], resultId=rid, step=dict(id=rid, duration=5)),
            }
            return json.dumps(
                dict(method=method, params=params[method]), separators=(",", ":")
            ).encode()

        starts = [row("onTestBegin", i) for i in range(12)]
        ends = [row("onTestEnd", i) for i in range(12)]
        steps = [row("onStepEnd", i) for i in range(12)]
        before = (
            HEADER,
            CONFIG,
            project_with(*keys),
            BEGIN,
            *starts,
            *steps,
            *reversed(steps),
            ends[0],
        )
        self.assertEqual(read_slot(self.report(*before, *steps[1:], *ends[1:], END), 2, True), 1)
        with self.assertRaisesRegex(ValueError, "without matching"):
            read_slot(self.report(*before, steps[0], *ends[1:], END), 2, True)

    def test_compact_attempts_validate_the_entire_record(self):
        start = b'{"method":"onTestBegin","params":{"testId":"t","result":{"id":"a"}}}'
        end = b'{"method":"onTestEnd","params":{"test":{"testId":"t"},"result":{"id":"a","status":"passed"}}}'
        before = (HEADER, CONFIG, project_with("t"), BEGIN)
        for row in (end, end.replace(b'"params":', b'"params": \t'), end[:-1] + b',"extra":true}'):
            self.assertEqual(read_slot(self.report(*before, start, row, END), 2, True), 1)
        for row in (
            end + b"{}",
            end[:-1],
            end[:-1] + b',"params":{}}',
            end.replace(b'"id":"a"', b'"id":"a","id":"a"'),
        ):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "line 6: invalid JSON"):
                read_slot(self.report(*before, start, row, END), 2, True)

    def test_large_project_payload_keeps_nested_ids_and_validates_ignored_fields(self):
        entries = [
            {"testId": str(i), "title": "A" * 70, "location": {"line": i}} for i in range(1500)
        ]
        project = {"method": "onProject", "params": {"project": {"suites": [{"entries": entries}]}}}
        raw = json.dumps(project, separators=(",", ":")).encode()
        with self.assertRaisesRegex(ValueError, "1500 declared"):
            read_slot(self.report(HEADER, CONFIG, raw, BEGIN, END), 2, True)
        for bad in (
            raw.replace(b'"line":1}', b'"line":1,"line":2}', 1),
            raw.replace(b'"testId":"0"', b'"testId":"0","testId":"a"', 1),
        ):
            with self.assertRaisesRegex(ValueError, "line 3: invalid JSON"):
                read_slot(self.report(HEADER, CONFIG, bad, BEGIN, END), 2, True)

    def test_compact_steps_still_need_the_right_active_attempt(self):
        key = "a" * 20 + "-" + "b" * 20
        rid = "1" * 32
        start = {"method": "onTestBegin", "params": {"testId": key, "result": {"id": rid}}}
        end = {
            "method": "onTestEnd",
            "params": {"test": {"testId": key}, "result": {"id": rid, "status": "passed"}},
        }
        step = {
            "method": "onStepEnd",
            "params": {"testId": key, "resultId": rid, "step": {"id": "e" * 32, "duration": 12}},
        }
        raw = json.dumps(step, separators=(",", ":")).encode()
        before = (HEADER, CONFIG, project_with(key), BEGIN, start)
        begin = raw.replace(b"onStepEnd", b"onStepBegin").replace(
            b'"duration":12', b'"title":"escaped \\"ok\\"","info":{"n":1}'
        )
        steps = [begin, raw, begin, raw]
        nested = raw.replace(b"onStepEnd", b"onStepBegin").replace(
            b'"duration":12',
            b'"parentStepId":"' + b"f" * 32 + b'","title":"hook","category":"hook","startTime":12',
        )
        self.assertEqual(
            read_slot(self.report(*before, nested, nested + b"\r", raw, end, END), 2, True), 1
        )
        self.assertEqual(read_slot(self.report(*before, *steps, end, END), 2, True), 1)
        for late in (begin, raw):
            with self.assertRaisesRegex(ValueError, "without matching onTestBegin"):
                read_slot(self.report(*before, *steps, end, late, END), 2, True)
        spaced = raw.replace(b'"step":', b'"step": \t ')
        self.assertEqual(read_slot(self.report(*before, spaced, end, END), 2, True), 1)
        for bad in (
            raw.replace(b"1" * 32, b"2" * 32),
            raw.replace(b"a" * 20, b"c" * 20),
            raw.replace(b'"duration":12', b'"duration":12,"duration":1'),
            raw.replace(b":12}", b":01}"),
            begin.replace(b'"n":1', b'"n":1,"n":2'),
            nested.replace(b'"hook"', b'"bad\x04title"'),
            nested.replace(b'"category"', b'"title"'),
            nested.replace(b'"startTime":12', b'"startTime":01'),
            nested + b"{}",
            raw[:-2] + b',"resultId":"other"}}',
            raw + b"{}",
        ):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "line 10:"):
                read_slot(self.report(*before, *steps, bad, end, END), 2, True)

    def test_compact_log_still_checks_json_encoding_and_phase(self):
        log = b'{"method":"onStdIO","params":{"type":"stdout","data":"hello","isBase64":false}}'
        ids = b'"testId":"' + b"a" * 20 + b"-" + b"b" * 20 + b'","resultId":"' + b"1" * 32 + b'",'
        tagged = log.replace(b'"type"', ids + b'"type"')
        self.assertEqual(read_slot(self.report(HEADER, CONFIG, BEGIN, tagged, END), 2, True), 1)
        for bad in (
            tagged.replace(ids, ids + ids),
            tagged + b"{}",
            tagged.replace(b"hello", b'x","data":"y'),
        ):
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                read_slot(self.report(HEADER, CONFIG, BEGIN, bad, END), 2, True)
        spaced = log.replace(b'"data":', b'"data":   ')
        self.assertEqual(read_slot(self.report(HEADER, CONFIG, BEGIN, spaced, END), 2, True), 1)
        for value in (b"\\u2764", b"world", b"\xc3\xa9"):
            path = self.report(HEADER, CONFIG, BEGIN, log.replace(b"hello", value), END)
            self.assertEqual(read_slot(path, 2, True), 1)
        for value in (b"\xff", b"\t", b"\\x", b'","data":"again'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "line 4:"):
                read_slot(
                    self.report(HEADER, CONFIG, BEGIN, log.replace(b"hello", value), END), 2, True
                )
        with self.assertRaisesRegex(ValueError, "after onEnd"):
            read_slot(self.report(HEADER, CONFIG, BEGIN, END, log), 2, True)

    def test_v2_cross_checks_project_declarations_without_masking_failed_setup(self):
        suite = {"entries": [{"entries": [{"testId": "declared"}]}]}
        project = {"method": "onProject", "params": {"project": {"suites": [suite]}}}
        failed = {"method": "onEnd", "params": {"result": {"status": "failed"}}}
        start = {"method": "onTestBegin", "params": {"testId": "other", "result": {"id": "1"}}}
        finish = {
            "method": "onTestEnd",
            "params": {"test": {"testId": "other"}, "result": {"id": "1", "status": "passed"}},
        }
        before = (HEADER, CONFIG, project, BEGIN)
        self.assertEqual(read_slot(self.report(*before, failed), 2, True), 1)
        with self.assertRaisesRegex(ValueError, "1 declared test.*without a result"):
            read_slot(self.report(*before, END), 2, True)
        for events in [before, (HEADER, CONFIG, BEGIN)]:
            with self.assertRaisesRegex(ValueError, "undeclared test"):
                read_slot(self.report(*events, start, finish, END), 2, True)

    def test_test_status_is_required_and_uses_test_result_spelling(self):
        start = {"method": "onTestBegin", "params": {"testId": "a", "result": {"id": "1"}}}
        for status in (
            "passed",
            "failed",
            "skipped",
            "timedOut",
            "interrupted",
            None,
            "timedout",
            [],
        ):
            result = {"id": "1"}
            if status is not None:
                result["status"] = status
            finish = {"method": "onTestEnd", "params": {"test": {"testId": "a"}, "result": result}}
            path = self.report(HEADER, CONFIG, project_with("a"), BEGIN, start, finish, END)
            with self.subTest(status=status):
                if status in (None, "timedout", []):
                    with self.assertRaisesRegex(
                        ValueError, "line 6: invalid onTestEnd result status"
                    ):
                        read_slot(path, 2, True)
                else:
                    self.assertEqual(read_slot(path, 2, True), 1)

    def test_json_whitespace_allowed_but_extra_records_on_a_line_rejected(self):
        padded = b' \t{"method":"onBegin"}  \r'
        self.assertEqual(read_slot(self.report(HEADER, CONFIG, padded, END), 2, True), 1)
        for suffix in (b"{}", b"\x0b", b"garbage", b"\xc2\xa0"):
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, "line 3"):
                read_slot(self.report(HEADER, CONFIG, padded + suffix, END), 2, True)

    def test_parallel_attempts_retries_and_orphan_steps(self):
        def start(t, key):
            return {"method": "onTestBegin", "params": {"testId": t, "result": {"id": key}}}

        def finish(t, key):
            return {
                "method": "onTestEnd",
                "params": {"test": {"testId": t}, "result": {"id": key, "status": "passed"}},
            }

        step = {"method": "onStepBegin", "params": {"testId": "b", "resultId": "2"}}
        a, b = start("a", "1"), start("b", "2")
        x, y = finish("a", "1"), finish("b", "2")
        good = [a, b, step, y, start("b", "3"), x, finish("b", "3")]
        self.assertEqual(
            read_slot(
                self.report(HEADER, CONFIG, project_with("a", "b"), BEGIN, *good, END), 2, True
            ),
            1,
        )
        for rows in ([step], [a, step, x], [x], [a, a, x], [a, finish("b", "1")], [a, x, x]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read_slot(
                    self.report(HEADER, CONFIG, project_with("a", "b"), BEGIN, *rows, END), 2, True
                )

    def test_attachments_must_belong_to_an_active_attempt(self):
        before = (HEADER, CONFIG, project_with("t"), BEGIN)
        start = {"method": "onTestBegin", "params": {"testId": "t", "result": {"id": "r"}}}
        finish = {
            "method": "onTestEnd",
            "params": {"test": {"testId": "t"}, "result": {"id": "r", "status": "passed"}},
        }

        def attach(test_id, result_id):
            return {
                "method": "onAttach",
                "params": {
                    "testId": test_id,
                    "resultId": result_id,
                    "attachments": [
                        {"name": "note", "contentType": "text/plain", "base64": "YQ=="}
                    ],
                },
            }

        valid = attach("t", "r")
        path = self.report(*before, start, valid, finish, END)
        self.assertEqual(read_slot(path, 2, True), 1)
        for events in (
            (start, attach("wrong", "r"), finish),
            (start, attach("t", "wrong"), finish),
            (start, finish, valid),
        ):
            path = self.report(*before, *events, END)
            self.assertEqual(read_slot(path, 2), 1)
            with self.assertRaisesRegex(ValueError, "onAttach without matching onTestBegin"):
                read_slot(path, 2, True)

    def test_missing_test_end_identifies_start_without_disclosing_its_id(self):
        start = {
            "method": "onTestBegin",
            "params": {"testId": "internal", "result": {"id": "attempt"}},
        }
        path = self.report(HEADER, CONFIG, BEGIN, start, END)
        self.assertEqual(read_slot(path, 2), 1)
        with self.assertRaisesRegex(ValueError, "missing onTestEnd.*line 4") as error:
            read_slot(path, 2, True)
        self.assertNotIn("internal", str(error.exception))

    def test_long_event_across_read_buffers_preserves_next_line(self):
        event = {"method": "onStdIO", "params": {"data": "z" * 170000}}
        path = self.report(HEADER, CONFIG, BEGIN, event, END)
        self.assertEqual(read_slot(path, 2, True), 1)
        path = self.report(HEADER, CONFIG, BEGIN, event, b'{"method":"onEnd","method":"onEnd"}')
        with self.assertRaisesRegex(ValueError, "line 5: invalid JSON"):
            read_slot(path, 2, True)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "example.zip"

    def report(self, *rows):
        lines = [row if isinstance(row, bytes) else json.dumps(row).encode() for row in rows]
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("report.jsonl", b"\n".join(lines))
        return self.path

    def test_only_expected_run_counts(self):
        path = self.report(HEADER, CONFIG, BEGIN, END)
        self.assertEqual(read_slot(path, 2, expected_run="run-a"), 1)
        with self.assertRaisesRegex(ValueError, "shardcheckRun"):
            read_slot(path, 2, expected_run="run-b")

    def test_malformed_shapes_report_line_numbers(self):
        for head in [
            None,
            [],
            {"method": "onBlobReportMetadata", "params": []},
            b"[" * 5000 + b"]" * 5000,
            b"\xff",
        ]:
            with self.subTest(head_type=type(head)), self.assertRaisesRegex(ValueError, "line 1"):
                read_slot(self.report(head), 2)
        with self.assertRaisesRegex(ValueError, "line 2"):
            read_slot(self.report(HEADER, {"method": "onConfigure", "params": 5}), 2, True)

    def test_only_full_result_statuses_are_terminal(self):
        for status in ("passed", "failed", "timedout", "interrupted", "skipped", [], "timedOut"):
            end = {"method": "onEnd", "params": {"result": {"status": status}}}
            path = self.report(HEADER, CONFIG, BEGIN, end)
            with self.subTest(status=status):
                if status in ("skipped", [], "timedOut"):
                    with self.assertRaisesRegex(ValueError, "onEnd result"):
                        read_slot(path, 2, True)
                else:
                    self.assertEqual(read_slot(path, 2, True), 1)

    def test_legacy_configuration_may_omit_shard(self):
        legacy = {"method": "onConfigure", "params": {"config": {"version": "1.55.0"}}}
        path = self.report(HEADER, legacy, BEGIN, END)
        self.assertEqual(read_slot(path, 2, True), 1)
        with self.assertRaisesRegex(ValueError, "shardcheckRun"):
            read_slot(path, 2, expected_run="run-a")
        for config in (None, {"shard": None}, {"shard": {"current": True, "total": 2}}):
            bad = {"method": "onConfigure", "params": {"config": config}}
            with self.assertRaises(ValueError):
                read_slot(self.report(HEADER, bad, BEGIN, END), 2, True)

    def test_strict_checks_phases_and_event_names(self):
        project = {"method": "onProject", "params": {"project": {}}}
        for rows in [
            (project, CONFIG, BEGIN, END),
            (CONFIG, BEGIN, project, END),
            (CONFIG, {"method": "onTestBegin"}, BEGIN, END),
            (CONFIG, BEGIN, {"method": "unknown"}, END),
            (CONFIG, BEGIN, END, END),
            (CONFIG, BEGIN, BEGIN, END),
        ]:
            with self.subTest(methods=[r["method"] for r in rows]), self.assertRaises(ValueError):
                read_slot(self.report(HEADER, *rows), 2, True)

    def test_strict_limits_expanded_line_size(self):
        huge = b'{"method":"onStdIO","params":{"data":"' + b"a" * (8 << 20) + b'"}}'
        path = self.report(HEADER, CONFIG, BEGIN, huge, END)
        self.assertEqual(read_slot(path, 2), 1)
        with self.assertRaisesRegex(ValueError, "line 4:.*8 MiB"):
            read_slot(path, 2, True)

    def test_ambiguous_or_non_json_metadata_is_rejected(self):
        for field in [b'"total":1,"total":2', b'"other":NaN,"total":2']:
            raw = (
                b'{"method":"onBlobReportMetadata","params":{"shard":{"current":1,' + field + b"}}}"
            )
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "line 1"):
                read_slot(self.report(raw), 2)
