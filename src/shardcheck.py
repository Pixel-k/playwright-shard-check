"""Verify one flat directory of Playwright blob ZIPs before merge-reports."""

import json
import os
import re
import sys
from collections import defaultdict

VERSION = "0.1.0-rc.17"


def planned_total(value):
    """Accept a dynamic planner's complete shardIndex array without reading any reports."""
    if value.lstrip().startswith("["):
        try:
            slots = json.loads(value)
        except (ValueError, RecursionError):
            slots = []
        if (
            1 <= len(slots) <= 1024
            and all(type(slot) is int for slot in slots)
            and sorted(slots) == list(range(1, len(slots) + 1))
        ):
            return len(slots)
        raise ValueError("Set total to the full JSON index array 1..N. Skip empty plans.")
    try:
        count = int(value)
        if 1 <= count <= 1024:
            return count
    except ValueError:
        pass
    raise ValueError("Set total to an integer from 1 to 1024 or the full JSON index array.")


def matrix(text):
    """Support only a single explicit index array and matching singleton total."""
    lines = [s.partition("#")[0].rstrip() for s in text.splitlines()]
    lines = [s for s in lines if s]
    at = [i for i, s in enumerate(lines) if re.match(r"^ +shard(?:(?:Index|Total):|: *\[)", s)]
    if len(at) != 2 or at[1] != at[0] + 1:
        raise ValueError("expected adjacent shard arrays. Supply --total instead")
    prefix = " " * lines[at[0]].index("shard")
    # Look only within this block so overrides in unrelated jobs are harmless.
    for direction in (1, -1):
        i = at[0]
        while 0 <= i < len(lines) and lines[i].startswith(prefix):
            if re.match(r"(include|exclude)\s*:", lines[i][len(prefix) :]):
                raise ValueError("matrix overrides require --total")
            i += direction

    fields = {}
    for i in at:
        key, _, value = lines[i].removeprefix(prefix).partition(":")
        literal = value.strip()
        if not re.fullmatch(r"\[ *[1-9]\d*(?: *, *[1-9]\d*)* *\]", literal):
            raise ValueError(f"unsupported {key.strip()} array. Supply --total instead")
        fields["shardIndex" if key == "shard" else key] = json.loads(literal)
    if fields.keys() != {"shardIndex", "shardTotal"}:
        raise ValueError("expected one equally indented shard pair. Supply --total instead")
    n = len(fields["shardIndex"])
    if fields["shardTotal"] != [n] or sorted(fields["shardIndex"]) != list(range(1, n + 1)):
        raise ValueError("expected shardIndex 1..N and shardTotal [N]")
    return n


def check_plan(folder, total=None, *, suite_plan=None, **options):
    """Resolve a named or numbered plan once for either command-line adapter."""
    if suite_plan is None:
        return total, check(folder, total, **options)
    if options.get("expected_projects"):
        raise ValueError("use the projects map in --suite-plan instead of --expect-project")
    if (
        total is not None
        or options.get("inventory") is not None
        or options.get("unique_tests")
        or options.get("unsharded")
    ):
        raise ValueError(
            "--suite-plan cannot combine with --total, --workflow, --inventory, --unique-tests or --unsharded"
        )
    from inventory import load_suites

    suites = load_suites(suite_plan)
    return len(suites), check(folder, len(suites), suites=suites, **options)


def check(
    folder,
    total,
    strict=False,
    expected_run=None,
    inventory=None,
    *,
    unique_tests=False,
    unsharded=(),
    github_run=None,
    expect_config=None,
    expected_projects=(),
    suites=None,
):
    """Check a flat report family. Invalid plans are never successful checks."""
    import zipfile
    import zlib

    from blobcheck import read_report

    if type(total) is not int or not 1 <= total <= 1024:
        raise ValueError("expected total 1..1024 from the shard plan")
    if expected_run is not None and (not isinstance(expected_run, str) or not expected_run.strip()):
        raise ValueError("--run-id cannot be blank")
    if not os.fspath(folder).strip():
        raise ValueError("supply a report directory")
    issues, slots = [], defaultdict(list)
    required = set()
    named = suites is not None
    if named and (len(suites) != total or unsharded or inventory is not None or unique_tests):
        raise ValueError("expected one independent file plan per named suite")
    for name in suites if named else unsharded:
        if not re.fullmatch(r'[^/\\:*?"<>|\[\]\x00-\x1f]+\.zip', name) or name in required:
            raise ValueError("expected distinct exact .zip filenames without paths or patterns")
        required.add(name)
    if github_run is not None and (
        not isinstance(github_run, str) or not re.fullmatch("[1-9][0-9]*", github_run)
    ):
        raise ValueError("--github-run requires a positive decimal workflow run ID")
    if expect_config is not None:
        if not isinstance(expect_config, str) or not expect_config.strip():
            raise ValueError("--expect-config requires a nonblank recorded configFile")
        expect_config = expect_config.replace("\\", "/")
    if expected_projects:
        if (
            named
            or isinstance(expected_projects, str)
            or any(not isinstance(name, str) or not name.strip() for name in expected_projects)
        ):
            raise ValueError("--expect-project requires nonblank names for numbered shards")
        strict = True
    strict = strict or bool(required) or github_run is not None or expect_config is not None
    runs, github_runs = set(), set()
    if unique_tests and inventory is None:
        raise ValueError("--unique-tests requires --inventory")
    coverage = None
    if inventory is not None:
        from inventory import load_inventory

        coverage = load_inventory(inventory, unique_tests)
    try:
        with os.scandir(folder) as entries:
            paths = sorted(entries, key=lambda p: p.name)
    except (FileNotFoundError, NotADirectoryError) as exc:
        raise ValueError(
            "report directory unavailable. Check the download path and artifact pattern"
        ) from exc
    for path in paths:
        if path.is_symlink():
            issues.append(f"{path.name!a}: symlink, use regular files")
        elif path.is_dir():
            issues.append(f"{path.name!a}: nested directory, flatten reports first")
        elif path.name.lower().endswith(".zip"):
            if not path.is_file():
                issues.append(f"{path.name!a}: expected a regular file")
                continue
            if not path.name.endswith(".zip"):
                issues.append(f"{path.name!a}: use lowercase .zip for merge-reports")
                continue
            try:
                companion = path.name in required
                if named and not companion:
                    issues.append(f"unexpected suite {path.name!a}")
                    continue
                index, run_id, origin, config_file = read_report(
                    path.path,
                    total,
                    strict,
                    expected_run,
                    completed=None if companion else coverage,
                    unsharded=companion,
                    expected_suite=suites[path.name] if named else None,
                    expected_projects=() if companion else expected_projects,
                )
                if index is not None:
                    slots[index].append(path.name)
                if (
                    (named or index is not None)
                    and expect_config is not None
                    and (
                        not isinstance(config_file, str)
                        or config_file.replace("\\", "/") != expect_config
                    )
                ):
                    issues.append(f"{path.name!a}: missing or mismatched --expect-config")
                runs.add(run_id)
                if origin is not None:
                    github_runs.add(origin)
                if github_run is not None and (origin is None or origin[1] != github_run):
                    issues.append(f"{path.name!a}: missing or mismatched --github-run")
            except (
                KeyError,
                ValueError,
                TypeError,
                AttributeError,
                RuntimeError,
                EOFError,
                zipfile.BadZipFile,
                zlib.error,
            ) as exc:
                detail = str(exc)
                if isinstance(exc, zipfile.BadZipFile) and path.name.startswith("._"):
                    detail += (
                        ". Possible macOS sidecar. Download only report ZIPs into a fresh folder"
                    )
                issues.append(f"{path.name!a}: {detail!a}")
    if required:
        label = "named suite" if named else "unsharded report"
        for name in sorted(required.difference(path.name for path in paths)):
            issues.append(f"missing {label} {name!a}")
    if len(runs) > 1:
        issues.append(
            "inconsistent metadata.shardcheckRun across reports. Check --run-id and retries"
        )
    if len(github_runs) > 1:
        issues.append("mixed GitHub Actions runs in metadata.ci.buildHref")
    if named:
        return issues
    for i in range(1, total + 1):
        if not slots[i]:
            issues.append(f"missing shard {i}")
        elif len(slots[i]) > 1:
            issues.append(f"duplicate shard {i}: {slots[i]!a}")
    if not issues and coverage is not None:
        return coverage.issues()
    return issues


def guidance(issues):
    """Return a fixed recovery hint safe for CI summaries."""
    if any("--expect-project" in issue for issue in issues):
        return "Check blob v2 project names, shared setup and matrix filters before merging."
    if any("suite test IDs differ" in issue or "without a result" in issue for issue in issues):
        return (
            "Check test discovery, filters, incomplete attempts and setup failures for this report."
        )
    if any(
        "suite files differ" in issue
        or "suite projects differ" in issue
        or "named suite" in issue
        or "unexpected suite" in issue
        for issue in issues
    ):
        return "Compare suite ZIP names, projects and files with the independent plan for this attempt."
    if any("mismatched --github-run" in issue for issue in issues):
        return "Check metadata.ci.buildHref and download reports from the expected GitHub run."
    if any("mismatched --expect-config" in issue for issue in issues):
        return "Check onConfigure.config.configFile and separate numbered suites before merging."
    if any(issue.startswith("mixed GitHub") for issue in issues):
        return "Download all artifacts from one workflow run. Check the selected run and retries."
    if any("missing shard metadata" in issue for issue in issues):
        return "Isolate numbered ZIPs or declare a required setup ZIP with --unsharded NAME.zip."
    if any(issue.startswith("test IDs on multiple shards") for issue in issues):
        return "Compare shard filters and test order. Disable unique-tests for shared setup."
    if issues[0].startswith(("missing test IDs", "unexpected test IDs")):
        return "Compare project names, filters and repeat counts. Check setup failures and early stops."
    if any(": 'line " in issue or "missing onTestEnd" in issue for issue in issues):
        return "Check producer logs and Playwright versions. Download the affected ZIP again."
    return "Check the artifact pattern, job attempts and ZIP filename collisions."


_USAGE = "usage: shardcheck FOLDER (--total N | --workflow FILE | --suite-plan FILE) [options]"
_HELP = """Verify one flat directory of Playwright blob ZIPs before merge-reports.

Choose one of
  --total N             Planned count (1..1024) or JSON index array [1,...,N]
  --suite-plan FILE     Named ZIPs with files, optional projects and test IDs (repeatable)
  --workflow FILE       Literal shardIndex (or shard) and shardTotal arrays

Options
  --strict              Validate events after the metadata header
  --json                Write expected count and issues as JSON
  --run-id KEY          Require config.metadata.shardcheckRun
  --github-run ID       Require the numeric GitHub workflow run ID
  --expect-config NAME  Require the recorded config for each planned report
  --expect-project NAME Allow numbered v2 projects by name or * pattern (repeatable)
  --inventory FILE      Check outcomes against an unsharded inventory.cjs manifest
  --unique-tests        Require one shard per ID (needs --inventory)
  --unsharded NAME.zip  Require a companion outside numbered inventory (repeatable)

Identity, inventory and companion checks imply --strict.

Other commands
  --demo                Run the offline demonstration
  --discover FILE [--suite NAME.zip] [-- Playwright selectors]
                        List tests in a trusted local project and create a new plan
  --export-reporter FILE  Create inventory.cjs without overwriting an existing file
  --version             Show the version
  -h, --help            Show this help

Exit 0 complete, 1 report issues, 2 input error."""


def _parse(args):
    """Consume exact long options, preserving positional order and repeated companions."""
    switches = {"--json", "--strict", "--unique-tests"}
    values = {
        "--suite-plan",
        "--expect-project",
        "--total",
        "--workflow",
        "--inventory",
        "--run-id",
        "--github-run",
        "--expect-config",
    }
    options = {}
    companions = []
    folders = []
    tokens = iter(args)
    for token in tokens:
        if token == "--":
            if folders:
                raise ValueError("-- must precede the report directory")
            folders.extend(tokens)
            break
        if token in ("-h", "--help", "--version"):
            if len(args) != 1 and not (
                token != "--version" and len(args) == 2 and len(folders) == 1
            ):
                raise ValueError(f"run {token} separately from a report check")
            print("shardcheck " + VERSION if token == "--version" else _USAGE + "\n\n" + _HELP)
            return None
        if token in switches:
            options[token] = True
            continue
        if not token.startswith("-") or token == "-":
            folders.append(token)
            continue
        name, equals, value = token.partition("=")
        if name not in values and name != "--unsharded":
            raise ValueError(f"unknown option {name!a}. See --help")
        if not equals:
            value = next(tokens, None)
            if value is None or (
                value.startswith("-") and value != "-" and not value[1:].isdigit()
            ):
                raise ValueError(f"{name} requires a value. Use {name}=VALUE for a leading dash")
        if name == "--unsharded":
            companions.append(value)
            continue
        if name in ("--suite-plan", "--expect-project"):
            options.setdefault(name, []).append(value)
            continue
        if name == "--total":
            value = planned_total(value)
        if name in options and options[name] != value:
            raise ValueError(f"conflicting values for {name}")
        options[name] = value
    if len(folders) != 1:
        raise ValueError("supply one report directory")
    if sum(k in options for k in ("--total", "--workflow", "--suite-plan")) != 1:
        raise ValueError("choose exactly one of --total, --workflow or --suite-plan")
    if "--workflow" in options:
        from pathlib import Path

        workflow = Path(options["--workflow"])
        if not workflow.is_file():
            raise ValueError("--workflow requires a regular file")
        options["--total"] = matrix(workflow.read_text(encoding="utf-8-sig"))
    return folders[0], options, companions


def main():
    args = sys.argv[1:]
    if args == ["--demo"]:
        from demo import demo

        return demo()
    try:
        if args[:1] == ["--discover"]:
            from discovery import discover

            discover(args[1:])
            return 0
        if args[:1] == ["--export-reporter"]:
            from pathlib import Path

            from discovery import export_reporter

            if len(args) != 2 or Path(args[1]).suffix != ".cjs":
                raise ValueError("--export-reporter needs one new .cjs path")
            export_reporter(Path(args[1]))
            return 0
        parsed = _parse(args)
        if parsed is None:
            return 0
        folder, options, companions = parsed
        n, issues = check_plan(
            folder,
            options.get("--total"),
            suite_plan=options.get("--suite-plan"),
            strict="--strict" in options,
            expected_run=options.get("--run-id"),
            inventory=options.get("--inventory"),
            unique_tests="--unique-tests" in options,
            unsharded=companions,
            github_run=options.get("--github-run"),
            expect_config=options.get("--expect-config"),
            expected_projects=options.get("--expect-project", ()),
        )
    except (OSError, ValueError) as exc:
        print(_USAGE, file=sys.stderr)
        print(f"shardcheck: error: {exc}", file=sys.stderr)
        return 2
    if "--json" in options:
        print(json.dumps(dict(expected=n, issues=issues)))
    elif issues:
        print("\n".join(issues))
        print(guidance(issues), file=sys.stderr)
    elif "--suite-plan" in options:
        print(f"OK: all {n} named suites matched their plan")
    else:
        suffix = ", inventory matched" if "--inventory" in options else ""
        if companions:
            suffix += f", {len(companions)} unsharded validated"
        print(f"OK: all {n} shard numbers present once{suffix}")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
