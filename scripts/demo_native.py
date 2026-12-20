"""Reproduce the duplicate shard with a local @playwright/test. No browser required."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from _source import passing_ids

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def run(root, env, *cmd, expected=0):
    result = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=90)
    if result.returncode != expected:
        raise RuntimeError(
            f"{cmd} exited {result.returncode}, expected {expected}\n{result.stdout}\n{result.stderr}"
        )
    return result


def reproduce(root, package):
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("PLAYWRIGHT_", "PW_", "PWTEST_"))
    }
    cli = ("node", package / "cli.js")
    print("Playwright", run(root, env, *cli, "--version").stdout.strip(), flush=True)
    (root / "sample.spec.js").write_text(
        f"const {{ test }} = require({json.dumps(str(package))})\n"
        "for (let i = 1; i <= 28; i++) test('case ' + i, async () => {})\n",
        encoding="utf-8",
    )
    (root / "playwright.config.js").write_text(
        "module.exports = { fullyParallel: true, workers: 1, reporter: 'blob' }\n"
    )
    intact = root / "intact"
    intact.mkdir()
    for slot in (1, 2):
        run(root, env, *cli, "test", f"--shard={slot}/2")
        (blob,) = (root / "blob-report").glob("*.zip")
        shutil.move(blob, intact / f"{slot}.zip")

    duplicate = shutil.copytree(intact, root / "duplicate")
    shutil.copyfile(duplicate / "1.zip", duplicate / "2.zip")
    print("Copied 1.zip over 2.zip in a separate folder.\n")
    row = "{:<15} {:>4}  {:>6}  {:>10}  {:>10}  {}"
    print(row.format("Reports", "ZIPs", "Passes", "Unique IDs", "Merge exit", "Shard check"))
    for folder, label, distinct, status in [
        (intact, "Intact", 28, 0),
        (duplicate, "Renamed copy", 14, 1),
    ]:
        reports = list(folder.glob("*.zip"))
        ids = [key for path in reports for key in passing_ids(path)]
        result = run(
            root,
            env,
            sys.executable,
            SRC / "shardcheck.py",
            folder,
            "--total",
            "2",
            "--json",
            expected=status,
        )
        issues = json.loads(result.stdout)["issues"]
        output = root / f"{folder.name}.json"
        merged = run(
            root,
            {**env, "PLAYWRIGHT_JSON_OUTPUT_FILE": str(output)},
            *cli,
            "merge-reports",
            "--reporter=json",
            folder,
        )
        stats = json.loads(output.read_bytes())["stats"]
        print(
            row.format(
                label,
                len(reports),
                stats["expected"],
                len(set(ids)),
                merged.returncode,
                "FAIL" if issues else "PASS",
            )
        )
        if (
            len(ids) != 28
            or len(set(ids)) != distinct
            or stats["expected"] != 28
            or any(stats[key] for key in ("unexpected", "flaky", "skipped"))
        ):
            raise RuntimeError(f"Native behavior changed for {label}. Review the results above.")
        if bool(issues) != bool(status) or (
            status
            and not all(
                any(msg in issue for issue in issues)
                for msg in ("missing shard 2", "duplicate shard 1")
            )
        ):
            raise RuntimeError(f"Unexpected checker diagnostics for {label}: {issues}")
        for issue in issues:
            print(f"  {issue}")
    print("\nBoth merges succeeded. Only the intact set covered all 28 tests.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "package", nargs="?", type=Path, default=ROOT / "node_modules/@playwright/test"
    )
    package = parser.parse_args().package.resolve()
    if not shutil.which("node") or not (package / "cli.js").is_file():
        parser.error(
            "Install Node and @playwright/test locally, or supply the @playwright/test directory."
        )
    with tempfile.TemporaryDirectory(prefix="shard demo ") as temp:
        reproduce(Path(temp), package)
