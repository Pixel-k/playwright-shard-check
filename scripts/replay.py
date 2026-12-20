"""Generate real Playwright blobs from local no-op tests. Never run upstream code."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from _source import check, matrix

SOURCES = [
    (
        "supabase/supabase",
        "de857509221c2e745da8a7fd540fb484c5ae939b",
        "studio-e2e-test.yml",
        "ab0582ee3c62e6f917240bbd92d8cf6723ac89547331ca6361cb5c8c68d06b78",
    ),
    (
        "plausible/analytics",
        "5b515a28f137fd97d8dc7b3f3501f80e95645082",
        "tracker.yml",
        "24fcd0862208728a67797aa8ffed24a1e015fb86739401b3a82f477c03ec8fce",
    ),
    (
        "nextcloud/server",
        "9b6cb1f361d4e2fa68d92926ad52574c5d319a4a",
        "playwright.yml",
        "cb2e01195c05b172b0ad8cf3fb60d39eeae563177092074d896542a0e81e3982",
    ),
    (
        "WordPress/gutenberg",
        "50219aa5bfc3d471f888a40748c59add0e657c33",
        "end2end-test.yml",
        "7f24fe8f6f974154a313751ddfc9bbaa165b1af207c2308ab2d42469b2201f4a",
    ),
    (
        "penpot/penpot",
        "366d8de68a3d90dc2e0eaa732cdecf43a6224156",
        "tests-e2e.yml",
        "485ff8325e0d546d8e97392e480db401742cd8576fee816e8b20651af26e176d",
    ),
    (
        "element-hq/element-web",
        "adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f",
        "build-and-test.yaml",
        "b26aabc1e4a78fe9e557bf083f4367729563ad080ca34d5233cadf1fe4192f48",
    ),
    (
        "documenso/documenso",
        "9ffe6f6dddc080e511b3dfac22e9de7f7d1f28b5",
        "e2e-tests.yml",
        "d1db252ac92cf5cb55fa6f47dec26be8215935f8852d0157f40db3994ee319c1",
    ),
    (
        "toeverything/AFFiNE",
        "133be91a5d7131b8a5126e94f2b1ff5278b06bb3",
        "build-test.yml",
        "d2c374d86e44865d46390d6280dd1547c7a684f27485922d9645d56c62de8627",
    ),
]


def layout(source, cache):
    repo, sha, name, digest = source
    if cache:
        data = (cache / name).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/{repo}/{sha}/.github/workflows/{name}"
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read()
    data = data.replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"unexpected workflow contents: {name}")
    # Adapters apply only to digest-pinned inputs. Never evaluate workflow code.
    text = data.decode()
    if repo == "toeverything/AFFiNE":
        # Other jobs use strategy.job-total and unrelated shard lists.
        job = text.split("\n  copilot-e2e-test:\n", 1)[1]
        text = re.split(r"^  \S", job, maxsplit=1, flags=re.MULTILINE)[0]
    if repo == "WordPress/gutenberg":
        text = text.replace(" part:", " shardIndex:").replace(" totalParts:", " shardTotal:")
    if repo == "penpot/penpot":
        (literal,) = re.findall(r"inputs\.shards \|\| '(\[.*?\])'", text)
        slots = json.loads(literal)
        if slots != list(range(1, len(slots) + 1)):
            raise ValueError("unexpected Penpot default")
        return len(slots)
    if repo == "element-hq/element-web":
        (default,) = re.findall(r"NUM_RUNNERS: .*'schedule' && 1 \|\| (\d+)", text)
        return int(default)
    if repo == "documenso/documenso":
        pairs = re.findall(r"--project=ui --shard=(\d+)/(\d+)", text)
        if pairs != [(str(i), str(len(pairs))) for i in range(1, len(pairs) + 1)]:
            raise ValueError("unexpected UI shard arguments")
        return len(pairs)
    return matrix(text)


def truncate(path):
    """Only modify a fresh copy of a locally generated no-op report."""
    with zipfile.ZipFile(path) as archive:
        rows = archive.read("report.jsonl").splitlines()
    if json.loads(rows[-1])["method"] != "onEnd":
        raise RuntimeError("unexpected report ending")
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("report.jsonl", b"\n".join(rows[:-1]) + b"\n")


def verify_issues(case, issues, strict):
    required = {
        "intact": (),
        "removed": ("missing shard 2",),
        "replaced": ("duplicate shard 1", "missing shard 2"),
        "truncated": ("missing onEnd", "missing shard 2") if strict else (),
    }[case]
    if len(issues) != len(required) or any(
        not any(reason in issue for issue in issues) for reason in required
    ):
        raise RuntimeError(f"unexpected diagnostics for {case} (strict={strict}): {issues}")


def replay(root, pw, cache, fresh=False):
    cli = ["node", str(pw / "cli.js")]
    # Inherited reporter paths could redirect output outside our temporary tree.
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("PLAYWRIGHT_", "PW_", "PWTEST_"))
    }

    def run(*args):
        return subprocess.check_output([*cli, *args], cwd=root, env=env, timeout=90)

    print(run("--version").decode().strip())
    (root / "pilot.spec.js").write_text(
        "const {test}=require(" + json.dumps(str(pw)) + ");\n"
        "for(let i=1;i<=24;i++)test('case '+i,async()=>{});"
    )
    (root / "playwright.config.js").write_text(
        "module.exports={fullyParallel:true,workers:1,reporter:'blob'};"
    )
    print("repository slots case merge_exit expected_tests checker_issues strict_issues")
    # Only the width reaches the synthetic suite. Check every pin before starting workers.
    plans = [(source[0], layout(source, cache)) for source in SOURCES]
    for index, (repo, n) in enumerate(plans):
        if not 2 <= n <= 24:
            raise ValueError(f"unsupported replay width {n}")
        base = root / (f"repo-{index}" if fresh else f"width-{n}")
        if not base.exists():
            base.mkdir()
            for i in range(1, n + 1):
                run("test", f"--shard={i}/{n}")
                (blob,) = (root / "blob-report").glob("*.zip")
                shutil.copy(blob, base / f"{i}.zip")
        for case in ("intact", "removed", "replaced", "truncated"):
            folder = shutil.copytree(base, root / f"{index}-{case}")
            if case == "removed":
                (folder / "2.zip").unlink()
            if case == "replaced":
                shutil.copy(folder / "1.zip", folder / "2.zip")
            if case == "truncated":
                truncate(folder / "2.zip")
            errors = check(folder, n)
            strict = subprocess.run(
                [
                    sys.executable,
                    str((Path(__file__).resolve().parents[1] / "src/shardcheck.py")),
                    str(folder),
                    "--total",
                    str(n),
                    "--strict",
                    "--json",
                ],
                check=False,
                stdout=subprocess.PIPE,
                timeout=30,
            )
            issues = json.loads(strict.stdout)["issues"]
            if strict.returncode != int(case != "intact"):
                raise RuntimeError(f"unexpected strict result: {issues}")
            verify_issues(case, errors, False)
            verify_issues(case, issues, True)
            merge = subprocess.run(
                [*cli, "merge-reports", "--reporter=json", str(folder)],
                check=False,
                cwd=root,
                capture_output=True,
                env=env,
                timeout=90,
            )
            if merge.returncode != int(case == "truncated"):
                raise RuntimeError(merge.stderr.decode(errors="replace"))
            count = "-" if merge.returncode else json.loads(merge.stdout)["stats"]["expected"]
            print(
                repo,
                n,
                case,
                merge.returncode,
                count,
                json.dumps(errors),
                json.dumps(issues),
                flush=True,
            )
            # Fully parallel Playwright gives the first remainder slots one extra test.
            size, remainder = divmod(24, n)
            expected = {
                "intact": 24,
                "removed": 24 - size - (remainder >= 2),
                "replaced": 24 + (remainder == 1),
                "truncated": "-",
            }
            if count != expected[case]:
                raise RuntimeError(f"expected {expected[case]} merged passes, got {count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pw", type=Path, default=Path("node_modules/@playwright/test"))
    parser.add_argument("--cache", type=Path, help="directory containing pinned YAML files")
    parser.add_argument("--fresh", action="store_true", help="regenerate blobs for repeated widths")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        replay(Path(temp), args.pw.resolve(), args.cache, args.fresh)
