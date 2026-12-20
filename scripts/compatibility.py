"""Probe installed Playwright versions with retries, failures, empty and missing shards."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from _source import check, check_plan


def verify_discovery_command(pw, root, env):
    """Use the CLI in a real project without exporting a reporter or setting plan variables."""
    cli = root / "standalone checker.pyz"
    build = Path(__file__).resolve().parents[1] / "build.py"
    subprocess.run([sys.executable, str(build), str(cli)], check=True, timeout=30)
    target = root / "selected tests.json"
    args = [sys.executable, str(cli), "--discover", str(target)]
    # This temporary project borrows the installation under test.
    options = {"cwd": root, "env": {**env, "NODE_PATH": str(pw.parent.parent)}, "timeout": 60}
    subprocess.run(args, check=True, **options)
    if json.loads(target.read_bytes()) != json.loads((root / "inventory.json").read_bytes()):
        raise RuntimeError("one-command inventory differed from independent discovery")
    original = target.read_bytes()
    result = subprocess.run(args, capture_output=True, **options)
    if result.returncode != 2 or target.read_bytes() != original:
        raise RuntimeError("existing inventory was not protected")
    target.unlink()
    if not (root / "suite-plan.json").exists():
        print("verified one-command inventory")
        return
    subprocess.run([*args, "--suite", "retry.zip", "--", "--grep=flaky"], check=True, **options)
    if json.loads(target.read_bytes()) != json.loads((root / "suite-plan.json").read_bytes()):
        raise RuntimeError("one-command named discovery differed from independent discovery")
    print("verified one-command discovery with and without a suite")


def verify_named_suite(cli, root, env, pw):
    """Compare a real unsharded report with an independent source selection."""
    directory = root / "named"
    directory.mkdir()
    plan = root / "suite-plan.json"
    reporter = Path(__file__).resolve().parents[1] / "src/inventory.cjs"
    discovery = [*cli, "test", "--list", f"--reporter={reporter}"]
    for target, filters in [(plan, ["--grep", "flaky"]), (root / "full.json", [])]:
        subprocess.run(
            [*discovery, *filters],
            cwd=root,
            check=True,
            timeout=60,
            env={**env, "SHARDCHECK_SUITE": "retry.zip", "SHARDCHECK_INVENTORY": str(target)},
        )
    expected = json.loads(plan.read_bytes())
    if (
        expected.get("suites") != {"retry.zip": ["probe.spec.js"]}
        or len(expected["tests"]["retry.zip"]) != 1
        or "projects" in expected
    ):
        raise RuntimeError("unnamed project should supply files and IDs only")
    # Include a shared dependency, skip a selected project with no matching files
    # and ignore the browser that was not selected.
    (root / "projects.config.js").write_text(
        "module.exports={projects:[{name:'setup'},"
        "{name:'firefox',dependencies:['setup']},{name:'webkit'},"
        "{name:'empty',testMatch:'**/absent.spec.js'}]};"
    )
    selected = subprocess.check_output(
        [*discovery, "--config=projects.config.js", "--project=firefox", "--project=empty"],
        cwd=root,
        env={**env, "SHARDCHECK_SUITE": "firefox.zip"},
        timeout=60,
    )
    if json.loads(selected).get("projects") != {"firefox.zip": ["firefox", "setup"]}:
        raise RuntimeError("named discovery did not identify the selected projects")
    subprocess.run(
        [*cli, "test", "--grep", "flaky"],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
        timeout=90,
    )
    (report,) = (root / "blob-report").glob("*.zip")
    shutil.copy(report, directory / "retry.zip")
    if check_plan(directory, suite_plan=plan, expected_run="probe") != (1, []):
        raise RuntimeError("unsharded retry did not match the named suite")
    _, issues = check_plan(directory, suite_plan=root / "full.json")
    if not any("suite test IDs differ (1 missing" in issue for issue in issues):
        raise RuntimeError(f"missing test in present file went undetected: {issues}")
    wrong = root / "wrong.json"
    wrong.write_text('{"version":1,"suites":{"retry.zip":["other.spec.js"]}}')
    _, issues = check_plan(directory, suite_plan=wrong)
    if not any("suite files differ" in issue for issue in issues):
        raise RuntimeError(f"wrong suite assignment missed: {issues}")
    print("named suite and incorrect assignment verified")


def verify_incomplete_retry(reports, target):
    """Lose a single test result while retaining the terminal report event."""
    shutil.copytree(reports, target)
    path = target / "1.zip"
    with zipfile.ZipFile(path) as archive:
        lines = archive.read("report.jsonl").splitlines(keepends=True)
    first = next(i for i, line in enumerate(lines) if json.loads(line)["method"] == "onTestEnd")
    del lines[first]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("report.jsonl", b"".join(lines))
    issues = check(target, 3, strict=True)
    if check(target, 3) or not any("missing onTestEnd" in issue for issue in issues):
        raise RuntimeError(f"unexpected incomplete retry result: {issues}")
    print("incomplete retry", issues)


def verify_ambiguous_discovery(discovery, pw, root, env):
    """A literal repeat suffix can collide with a generated repeat ID."""
    (root / "collision.spec.js").write_text(
        "const { test } = require(" + json.dumps(str(pw)) + ");\n"
        "test('case', () => {});\n"
        "test('case (repeat:1)', () => {});\n",
        encoding="utf-8",
    )
    for job in ({}, {"SHARDCHECK_SUITE": "east.zip"}):
        target = root / "ambiguous.json"
        result = subprocess.run(
            [*discovery, "collision.spec.js", "--repeat-each=2"],
            cwd=root,
            env={**env, **job, "SHARDCHECK_INVENTORY": str(target)},
            capture_output=True,
            timeout=60,
        )
        if result.returncode != 1 or target.exists() or b"duplicate test IDs" not in result.stderr:
            raise RuntimeError(f"ambiguous discovery was not rejected: {result.stderr!r}")
    print("rejected duplicate discovery IDs in numbered and named plans")


def probe(pw, root):
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("PLAYWRIGHT_", "PW_", "PWTEST_", "SHARDCHECK_"))
    }
    cli = ["node", str(pw / "cli.js")]
    version = subprocess.check_output([*cli, "--version"], text=True).strip()
    (root / "probe.spec.js").write_text(
        "const { test, expect } = require(" + json.dumps(str(pw)) + ");\n"
        "test('flaky', async ({}, info) => {\n"
        "  await info.attach('attempt', {body:String(info.retry), contentType:'text/plain'});\n"
        "  expect(info.retry).toBe(1);\n"
        "});\n"
        "test('failure', async () => expect(1).toBe(2));\n",
        encoding="utf-8",
    )
    (root / "playwright.config.js").write_text(
        "module.exports={fullyParallel:true,workers:1,retries:1,metadata:{shardcheckRun:'probe'},reporter:'blob'};"
    )
    reports = root / "reports"
    reports.mkdir()
    plan = root / "inventory.json"
    reporter = Path(__file__).resolve().parents[1] / "src/inventory.cjs"
    discovery = [*cli, "test", "--list", f"--reporter={reporter}"]
    for expected in (0, 1):  # Writing the same path twice must fail on every supported version.
        listed = subprocess.run(
            discovery,
            cwd=root,
            env={**env, "SHARDCHECK_INVENTORY": str(plan)},
            timeout=60,
            capture_output=True,
        )
        if listed.returncode != expected:
            raise RuntimeError(f"unexpected inventory write result: {listed.stderr!r}")
    ids = json.loads(plan.read_bytes())["tests"]
    if len(set(ids)) != 2:
        raise RuntimeError("expected two discovered tests")
    found = subprocess.check_output(
        discovery, cwd=root, env={**env, "SHARDCHECK_FIND_ID": ids[0]}, timeout=60
    )
    if json.loads(found)["title"][-1] != "flaky":
        raise RuntimeError("test ID lookup failed")
    for i, expected in enumerate([0, 1, 0], 1):
        run = subprocess.run(
            [*cli, "test", f"--shard={i}/3", "--pass-with-no-tests"],
            cwd=root,
            capture_output=True,
            env=env,
            timeout=90,
        )
        if run.returncode != expected:
            raise RuntimeError((run.stdout, run.stderr))
        (blob,) = (root / "blob-report").glob("*.zip")
        with zipfile.ZipFile(blob) as z:
            rows = [json.loads(line) for line in z.read("report.jsonl").splitlines()]
        print(
            version,
            i,
            rows[0]["params"].get("version"),
            sum(row["method"] == "onTestEnd" for row in rows),
            rows[-1]["params"]["result"]["status"],
            sorted({row["method"] for row in rows}),
            ["shard" in row["params"]["config"] for row in rows if row["method"] == "onConfigure"],
        )
        shutil.copy(blob, reports / f"{i}.zip")
    if rows[0]["params"].get("version") == 2:
        verify_named_suite(cli, root, env, pw)
    verify_discovery_command(pw, root, env)
    if issues := check(reports, 3, inventory=plan):
        raise RuntimeError(f"retry, failure and empty shard should cover the plan: {issues}")
    if issues := check(reports, 3, inventory=plan, unique_tests=True):
        raise RuntimeError(f"same-shard retries must remain valid: {issues}")
    print("inventory, stale path, lookup, retry and empty shard verified")
    verify_incomplete_retry(reports, root / "incomplete")
    for case in ("complete", "missing failure"):
        if case == "missing failure":
            (reports / "2.zip").unlink()
        for flag in ([], ["--strict"], ["--run-id", "probe"], ["--run-id", "other"]):
            result = subprocess.run(
                [
                    sys.executable,
                    str((Path(__file__).resolve().parents[1] / "src/shardcheck.py")),
                    str(reports),
                    "--total",
                    "3",
                    "--json",
                    *flag,
                ],
                capture_output=True,
                timeout=30,
            )
            print(case, flag, result.returncode, result.stdout.decode().strip())
            issues = json.loads(result.stdout)["issues"]
            if "other" in flag:
                if result.returncode != 1 or not any("shardcheckRun" in issue for issue in issues):
                    raise RuntimeError("run mismatch went undetected")
            elif issues != (
                [] if case == "complete" else ["missing shard 2"]
            ) or result.returncode != int(bool(issues)):
                raise RuntimeError("unexpected completeness result")
        merge_dir = shutil.copytree(reports, root / case)
        merged = subprocess.run(
            [*cli, "merge-reports", "--reporter=json", str(merge_dir)],
            cwd=root,
            capture_output=True,
            env=env,
            timeout=90,
        )
        if merged.returncode:
            raise RuntimeError(merged.stderr)
        stats = json.loads(merged.stdout)["stats"]
        print("merge", merged.returncode, stats)
        if stats["flaky"] != 1 or stats["unexpected"] != int(case == "complete"):
            raise RuntimeError("native merge behavior changed, revisit the compatibility notes")
    verify_ambiguous_discovery(discovery, pw, root, env)


if __name__ == "__main__":
    for source in sys.argv[1:] or ["node_modules/@playwright/test"]:
        with tempfile.TemporaryDirectory() as directory:
            probe(Path(source).resolve(), Path(directory))
