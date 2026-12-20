"""Read the shard identity and optionally check the blob report lifecycle."""

import json
import re
import zipfile
from io import BufferedReader

_HEADER_LIMIT = 64 * 1024
_EVENT_LIMIT = 8 * 1024 * 1024
_REPORT_LIMIT = 512 * 1024 * 1024


def read_slot(path, total, strict=False, expected_run=None):
    """Return a one-based shard index. Checking a run requires the full lifecycle."""
    return read_report(path, total, strict, expected_run)[0]


def read_report(
    path,
    total,
    strict=False,
    expected_run=None,
    *,
    completed=None,
    unsharded=False,
    expected_suite=None,
    expected_projects=(),
):
    """Read the slot and optional producer identities in one pass."""
    if expected_suite is not None:
        unsharded = True
    with zipfile.ZipFile(path) as archive:
        # Playwright merges every .jsonl member, including nested files.
        members = archive.infolist()
        if len(members) != 1:
            members = [m for m in members if m.filename.endswith(".jsonl")]
        if len(members) != 1 or members[0].filename != "report.jsonl":
            raise ValueError("expected one report.jsonl and no other .jsonl files")
        report = members[0]
        if report.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            raise ValueError("expected stored or deflated report.jsonl")
        strict = (
            strict
            or expected_run is not None
            or completed is not None
            or unsharded
            or bool(expected_projects)
        )
        if strict and report.file_size > _REPORT_LIMIT:
            raise ValueError("report.jsonl exceeds 512 MiB")
        # Share one buffer across the header and events. Limit read-ahead
        # when the caller needs only the slot number.
        size = 64 * 1024 if strict else 4096
        with BufferedReader(archive.open(report), buffer_size=size) as events:
            index, version = _read_header(
                events.readline(_HEADER_LIMIT + 1), total, unsharded, strict
            )
            if strict:
                run_id, github_run, config_file = _check_events(
                    events,
                    index,
                    total,
                    expected_run,
                    completed,
                    version,
                    expected_suite,
                    expected_projects,
                )
                return index, run_id, github_run, config_file
            return index, None, None, None


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def _reject_constant(_):
    raise ValueError("nonstandard numeric literal")


_DECODER = json.JSONDecoder(object_pairs_hook=unique_object, parse_constant=_reject_constant)


def _project_object(pairs):
    # JSON builds children before parents. Keep only the ID of a leaf test
    # instead of retaining all titles, locations and annotations for the suite.
    obj = unique_object(pairs)
    key = obj.get("testId")
    if (
        isinstance(key, str)
        and key
        and key.isascii()
        and obj.keys().isdisjoint(("entries", "suites", "project", "method"))
    ):
        return key.encode("ascii")  # JSON itself never yields bytes.
    return obj


_PROJECT_DECODER = json.JSONDecoder(
    object_pairs_hook=_project_object, parse_constant=_reject_constant
)


# Only the exact compact Playwright envelope can skip building the outer
# dictionaries. Decode variable payloads with the same duplicate-key checks.
_STEP = re.compile(
    r'\{"method":"onStep(?:Begin|End)","params":\{"testId":"([a-f0-9]{20}-[a-f0-9]{20})",'
    r'"resultId":"([a-f0-9]{32})","step":\{'
)
_SIMPLE_STEP = re.compile(
    r'\{"id":"[a-f0-9]{32}","duration":(?:0|[1-9][0-9]{0,14})\}\}\}[ \t\r\n]*'
)
_SIMPLE_BEGIN = re.compile(
    r'\{"id":"[a-f0-9]{32}",(?:"parentStepId":"[a-f0-9]{32}",)?'
    r'"title":"[^"\\\x00-\x1f]*","category":"[^"\\\x00-\x1f]*",'
    r'"startTime":(?:0|[1-9][0-9]{0,14})\}\}\}[ \t\r\n]*'
)
_PLAIN_LOG = (
    '{"method":"onStdIO","params":{"type":"stdout","data":"',
    '{"method":"onStdIO","params":{"type":"stderr","data":"',
)
_LOG_PREFIX = re.compile(
    r'\{"method": ?"onStdIO", ?"params": ?\{'
    r'(?:"testId":"[0-9a-f]{20}-[0-9a-f]{20}","resultId":"[0-9a-f]{32}",)?'
    r'"type": ?"std(?:out|err)", ?"data": ?(?=")'
)
_BEGIN_PREFIX = '{"method":"onTestBegin","params":{'
_END_PREFIX = '{"method":"onTestEnd","params":{'


# Only accept literal compact forms. Everything variable beyond the two
# identifiers is a bounded nonnegative JSON integer or a fixed literal.
_UINT = r"(?:0|[1-9][0-9]{0,14})"
_TEST_ID = r'"([a-f0-9]{20}-[a-f0-9]{20})"'
_RESULT_ID = r'"([a-f0-9]{32})"'
_COMPACT_BEGIN = re.compile(
    r'"testId":'
    + _TEST_ID
    + r',"result":\{"id":'
    + _RESULT_ID
    + r',"retry":'
    + _UINT
    + r',"workerIndex":'
    + _UINT
    + r',"parallelIndex":'
    + _UINT
    + r',"startTime":'
    + _UINT
    + r"\}\}\}[ \t\r\n]*"
)
_COMPACT_END = re.compile(
    r'"test":\{"testId":'
    + _TEST_ID
    + r',"expectedStatus":"passed","timeout":'
    + _UINT
    + r',"annotations":\[\]\},"result":\{"id":'
    + _RESULT_ID
    + r',"duration":'
    + _UINT
    + r',"status":"passed","errors":\[\]\}\}\}[ \t\r\n]*'
)


def _compact_log(text):
    # Both stream names have the same width. Decode the data string in place
    # and check only its short suffix, avoiding a copy of the whole line.
    if text.startswith(_PLAIN_LOG):
        pos = len(_PLAIN_LOG[0]) - 1
    elif prefix := _LOG_PREFIX.match(text):
        pos = prefix.end()
    else:
        return False
    _, end = _DECODER.raw_decode(text, pos)
    # Unusual whitespace or fields fall back to the full decoder.
    return text[end:] in ("}}\n", ',"isBase64":false}}\n', ',"isBase64":true}}\n')


def _event(text, number):
    """Parse an event that needs the full lifecycle check."""
    try:
        # Only JSON whitespace is legal. Check the entire line after raw_decode.
        if len(text) > 65536 and text.startswith(
            ('{"method":"onProject"', '{"method": "onProject"')
        ):
            event = _PROJECT_DECODER.decode(text)
        else:
            text = text.strip(" \t\r\n")
            # The prefix includes the opening brace. Consume exactly one
            # params object, falling back for additional or repeated fields.
            if text.startswith(_BEGIN_PREFIX):
                params, end = _DECODER.raw_decode(text, len(_BEGIN_PREFIX) - 1)
                if text[end:] == "}":
                    return "onTestBegin", params
            elif text.startswith(_END_PREFIX):
                params, end = _DECODER.raw_decode(text, len(_END_PREFIX) - 1)
                if text[end:] == "}":
                    return "onTestEnd", params
            event, end = _DECODER.raw_decode(text)
            if end != len(text):
                raise ValueError("trailing JSON data")
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"line {number}: invalid JSON event") from exc
    method = event.get("method") if isinstance(event, dict) else None
    if not isinstance(method, str) or not method or method.isspace():
        raise ValueError(f"line {number}: invalid event method")
    params = event["params"] if "params" in event else {}
    if not isinstance(params, dict):
        raise ValueError(f"line {number}: expected object params")
    return method, params


def _read_header(line, total, unsharded, strict):
    if len(line) > _HEADER_LIMIT:
        raise ValueError("line 1: metadata exceeds 64 KiB")
    try:
        method, params = _event(line.decode("utf-8"), 1)
    except UnicodeDecodeError as exc:
        raise ValueError("line 1: invalid JSON event") from exc
    if method != "onBlobReportMetadata":
        raise ValueError("line 1: unknown header")
    version = params.get("version")
    if strict and "version" in params and (type(version) is not int or version not in (1, 2)):
        raise ValueError("line 1: unsupported blob version, check Playwright compatibility")
    shard = params.get("shard")
    if unsharded:
        if shard is not None:
            raise ValueError("line 1: expected unsharded report")
        return None, version
    if not isinstance(shard, dict):
        raise ValueError("line 1: missing shard metadata")
    i, n = shard.get("current"), shard.get("total")
    if type(n) is not int or n != total:
        raise ValueError(f"line 1: expected total {total}")
    if type(i) is not int or not 1 <= i <= n:
        raise ValueError(f"line 1: expected index 1..{n}")
    return i, version


def _check_config(config, index, total, expected_run, number):
    if not isinstance(config, dict):
        raise ValueError(f"line {number}: missing onConfigure config object")
    # Older reporters include the shard only in the blob header.
    if index is None:
        if config.get("shard") is not None:
            raise ValueError(f"line {number}: expected unsharded onConfigure")
    elif "shard" in config:
        shard = config["shard"]
        if (
            not isinstance(shard, dict)
            or type(shard.get("current")) is not int
            or type(shard.get("total")) is not int
            or (shard["current"], shard["total"]) != (index, total)
        ):
            raise ValueError(f"line {number}: onConfigure shard differs from metadata")
    metadata = config.get("metadata")
    run_id = metadata.get("shardcheckRun") if isinstance(metadata, dict) else None
    if expected_run is not None and run_id != expected_run:
        raise ValueError(f"line {number}: missing or mismatched metadata.shardcheckRun")
    if run_id is not None and (not isinstance(run_id, str) or not run_id.strip()):
        raise ValueError(f"line {number}: invalid metadata.shardcheckRun")
    ci = metadata.get("ci") if isinstance(metadata, dict) else None
    href = ci.get("buildHref") if isinstance(ci, dict) else None
    # Playwright records the workflow run, which may span multiple attempts.
    # Ignore job-specific links and arbitrary metadata from other CI providers.
    origin = None
    if isinstance(href, str):
        match = re.fullmatch(
            r"https://github\.com/([\w.-]+/[\w.-]+)/actions/runs/([0-9]+)(?:/attempts/[0-9]+)?/?",
            href,
            re.ASCII | re.IGNORECASE,
        )
        if match:
            origin = (match[1].lower(), match[2])
    return run_id, origin, config.get("configFile")


# Setup can emit output and errors before the suite begins.
_AUXILIARY = {"onError", "onStdIO"}
_ATTEMPTS = {"onTestBegin", "onTestEnd", "onStepBegin", "onStepEnd", "onAttach"}


def _project_ids(params, number, files, projects):
    """Blob v2 stores tests and nested suites together in each entries array."""
    project = params.get("project")
    suites = project.get("suites") if isinstance(project, dict) else None
    if not isinstance(suites, list):
        raise ValueError(f"line {number}: invalid onProject suites")
    if files is None:
        yield from _entry_ids(suites, number)
        return
    if projects is not None and suites:
        name = project.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"line {number}: missing named suite project name")
        projects.add(name)
    for suite in suites:
        location = suite.get("location") if isinstance(suite, dict) else None
        file = location.get("file") if isinstance(location, dict) else None
        if (
            not isinstance(file, str)
            or not file.strip()
            or not isinstance(suite.get("entries"), list)
        ):
            raise ValueError(f"line {number}: expected a file suite with location.file")
        has_tests = False
        for key in _entry_ids(suite["entries"], number):
            has_tests = True
            yield key
        if not has_tests:
            raise ValueError(f"line {number}: named suite file declares no tests")
        files.add(file.replace("\\", "/"))


def _entry_ids(stack, number):
    while stack:
        entry = stack.pop()
        if isinstance(entry, bytes):
            yield entry.decode("ascii")
            continue
        if isinstance(entry, dict):
            if isinstance(entry.get("entries"), list):
                stack.extend(entry.pop("entries"))
                continue
            key = entry.get("testId")
            if isinstance(key, str) and key:
                yield key
                continue
        raise ValueError(f"line {number}: invalid onProject entry")


def _project_matches(name, patterns):
    from fnmatch import fnmatchcase

    if not isinstance(name, str) or not name.strip():
        return False
    # Only '*' is special. Playwright project names can contain '?' and '['.
    return any(
        fnmatchcase(name, pattern.replace("[", "[[]").replace("?", "[?]")) for pattern in patterns
    )


class _Results:
    """Own the attempt lifecycle and v2 declarations for one report."""

    def __init__(self, index, version, completed, expected_suite, expected_projects):
        if expected_suite is not None and version != 2:
            raise ValueError("line 1: named suites require blob version 2")
        if expected_projects and version != 2:
            raise ValueError("line 1: --expect-project requires blob version 2")
        self.expected_projects = expected_projects
        self.files = set() if expected_suite is not None else None
        self.projects = set() if expected_suite is not None and expected_suite.projects else None
        self.require_results = expected_suite is not None and expected_suite.tests is not None
        self.index = index
        self.active = {}
        self.declared = {} if version == 2 else None
        self.completed = completed
        self.step_prefixes = {}

    def valid_step(self, text):
        # Workers interleave events. Keep a bounded tuple per method so
        # startswith can match either ID pair without another regex scan.
        is_end = text.startswith('{"method":"onStepEnd"')
        prefixes = self.step_prefixes.get(is_end, ())
        if not text.startswith(prefixes):
            match = _STEP.match(text)
            if not match:
                return False
            attempt = self.active.get(match[2])
            if not attempt or attempt[0] != match[1]:
                return False
            prefixes = (match[0], *prefixes[:7])
            self.step_prefixes[is_end] = prefixes
        # _STEP fixes both ID widths, so each method has a single offset.
        pos = len(prefixes[0]) - 1
        # Long steps generally include params or location. Decode those once.
        if is_end:
            if _SIMPLE_STEP.fullmatch(text, pos):
                return True
        elif len(text) - pos < 205 and _SIMPLE_BEGIN.fullmatch(text, pos):
            return True
        _, end = _DECODER.raw_decode(text, pos)
        return text[end:] == "}}\n"

    def accept(self, method, params, number):
        if method == "onProject":
            if self.declared is not None:
                before = len(self.declared)
                for key in _project_ids(params, number, self.files, self.projects):
                    if key in self.declared:
                        raise ValueError(f"line {number}: duplicate declared test ID")
                    self.declared[key] = False
                if self.expected_projects and len(self.declared) > before:
                    if not _project_matches(params["project"].get("name"), self.expected_projects):
                        raise ValueError(f"line {number}: missing or mismatched --expect-project")
            return

        test = params.get("test") if method == "onTestEnd" else params
        test_id = test.get("testId") if isinstance(test, dict) else None
        result = params.get("result")
        if method in ("onStepBegin", "onStepEnd", "onAttach"):
            key = params.get("resultId")
        else:
            key = result.get("id") if isinstance(result, dict) else None
        if not isinstance(key, str) or not key or not isinstance(test_id, str) or not test_id:
            raise ValueError(f"line {number}: invalid {method} identifiers")
        status = result.get("status") if method == "onTestEnd" else None
        self.attempt(method, test_id, key, number, status)

    def attempt(self, method, test_id, key, number, status=None):
        active = self.active
        if method == "onTestBegin":
            if key in active:
                raise ValueError(f"line {number}: duplicate active onTestBegin")
            active[key] = (test_id, number)
            return
        attempt = active.get(key)
        if attempt is None or attempt[0] != test_id:
            raise ValueError(f"line {number}: {method} without matching onTestBegin")
        if method != "onTestEnd":
            return
        # TestResult uses timedOut. The run-level FullResult uses timedout.
        if status not in ("passed", "failed", "timedOut", "skipped", "interrupted"):
            raise ValueError(f"line {number}: invalid onTestEnd result status")
        del active[key]
        self.step_prefixes.clear()  # A finished attempt must never match again.
        if self.declared is not None:
            if test_id not in self.declared:
                raise ValueError(f"line {number}: result for undeclared test")
            self.declared[test_id] = True
        if self.completed is not None:
            self.completed.add(test_id, self.index)

    def finish(self, params, number):
        active = self.active
        if active:
            first = next(iter(active.values()))[1]
            if len(active) == 1:
                raise ValueError(f"missing onTestEnd for the attempt started at line {first}")
            raise ValueError(
                f"missing onTestEnd for {len(active)} attempts, first started at line {first}"
            )
        result = params.get("result")
        status = result.get("status") if isinstance(result, dict) else None
        if status not in ("passed", "failed", "timedout", "interrupted"):
            raise ValueError(f"line {number}: invalid onEnd result status")
        declared = self.declared
        if declared and (status == "passed" or self.require_results):
            missing = len(declared) - sum(declared.values())
            if missing:
                raise ValueError(f"line {number}: {missing} declared test(s) without a result")


def _check_events(
    stream, index, total, expected_run, completed, version, expected_suite, expected_projects
):
    expected = "onConfigure"
    results = _Results(index, version, completed, expected_suite, expected_projects)
    identity = None
    number = 1
    while line := stream.readline(_EVENT_LIMIT + 1):
        number += 1
        if len(line) > _EVENT_LIMIT:
            raise ValueError(f"line {number}: event exceeds 8 MiB")
        # Release the bytes before allocating the project's decoded objects.
        try:
            line = line.decode("utf-8")
            if line.startswith(('{"method":"onS', '{"method": "onS')):
                if line.startswith('{"method":"onStep'):
                    if results.active and results.valid_step(line):
                        continue
                elif expected in ("onBegin", "onEnd") and _compact_log(line):
                    continue
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"line {number}: invalid JSON event") from exc
        if expected == "onEnd":
            # Compact attempts already prove the identifiers are nonempty strings.
            # Pass them directly through the same lifecycle as decoded events.
            if line.startswith(_BEGIN_PREFIX):
                if match := _COMPACT_BEGIN.fullmatch(line, len(_BEGIN_PREFIX)):
                    results.attempt("onTestBegin", match[1], match[2], number)
                    del match
                    continue
            elif line.startswith(_END_PREFIX):
                if match := _COMPACT_END.fullmatch(line, len(_END_PREFIX)):
                    results.attempt("onTestEnd", match[1], match[2], number, "passed")
                    del match
                    continue
        method, params = _event(line, number)
        del line
        if expected is None:
            raise ValueError(f"line {number}: event after onEnd")
        if method != expected:
            if expected == "onEnd" and method in _ATTEMPTS:
                results.accept(method, params, number)
                continue
            if expected == "onBegin" and method == "onProject":
                results.accept(method, params, number)
                del params
                continue
            if expected != "onConfigure" and method in _AUXILIARY:
                continue
            raise ValueError(f"line {number}: unexpected event while waiting for {expected}")
        if method == "onConfigure":
            identity = _check_config(params.get("config"), index, total, expected_run, number)
            expected = "onBegin"
        elif method == "onBegin":
            if expected_suite is not None:
                expected_suite.verify(results.files, results.projects, results.declared)
            expected = "onEnd"
        else:
            results.finish(params, number)
            expected = None
    if expected:
        raise ValueError(f"missing {expected}")
    return identity
