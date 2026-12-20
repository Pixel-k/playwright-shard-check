"""Explicit discovery in a trusted Playwright checkout. Never invoked by report checks."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def export_reporter(destination):
    import zipfile

    source = Path(__file__).with_name("inventory.cjs")
    if source.parent.is_file():  # zip application
        with zipfile.ZipFile(source.parent) as archive:
            data = archive.read(source.name)
    else:
        data = source.read_bytes()
    with destination.open("xb") as output:
        output.write(data)


def discover(args):
    if not args or args[0].startswith("-") or not args[0].strip():
        raise ValueError("--discover needs a new output file")
    target = Path(args[0])
    if target.exists() or target.is_symlink() or not target.parent.is_dir():
        raise ValueError("choose a new discovery file in an existing directory")
    split = args.index("--") if "--" in args else len(args)
    options, selectors = args[1:split], args[split + 1 :]
    env = {k: v for k, v in os.environ.items() if not k.startswith("SHARDCHECK_")}
    if options:
        if len(options) != 2 or options[0] != "--suite" or not options[1].strip():
            raise ValueError("usage: --discover FILE [--suite NAME.zip] [-- Playwright selectors]")
        env["SHARDCHECK_SUITE"] = options[1]
    allowed = {
        "--config",
        "-c",
        "--project",
        "--grep",
        "-g",
        "--grep-invert",
        "--repeat-each",
        "--no-deps",
        "--test-list",
        "--test-list-invert",
    }
    for arg in selectors:
        if arg.startswith("-") and arg.partition("=")[0] not in allowed:
            raise ValueError("only file and selection arguments are allowed after -- in discovery")

    node = shutil.which("node")
    if not node:
        raise ValueError("discovery requires Node.js in a trusted Playwright project")
    package = subprocess.run(
        [node, "-p", "require.resolve('@playwright/test/package.json')"],
        capture_output=True,
        encoding="utf-8",
        env=env,
    )
    if package.returncode:
        raise ValueError("run --discover in a project with @playwright/test installed")
    cli = Path(package.stdout.strip()).with_name("cli.js")
    with tempfile.TemporaryDirectory(prefix="shard discovery ") as tmp:
        reporter = Path(tmp) / "inventory.cjs"
        plan = Path(tmp) / "plan.json"
        if "," in str(reporter):
            raise ValueError("choose a temporary directory without commas for discovery")
        export_reporter(reporter)
        result = subprocess.run(
            [node, cli, "test", "--list", "--forbid-only", f"--reporter={reporter}", *selectors],
            env={**env, "SHARDCHECK_INVENTORY": str(plan)},
        )
        if result.returncode or not plan.is_file():
            raise ValueError("Playwright discovery failed; no plan saved")
        from inventory import load_inventory, load_suites

        if options:
            load_suites(plan)
        else:
            load_inventory(plan, False)
        with plan.open("rb") as source, target.open("xb") as output:
            shutil.copyfileobj(source, output)
