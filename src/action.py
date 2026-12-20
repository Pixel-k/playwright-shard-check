"""Translate composite action inputs into the same checks as the CLI."""

import os
import re
import sys
from contextlib import suppress

from shardcheck import check_plan, guidance, planned_total


class InputError(ValueError):
    """A fixed Action input message safe to include in the job summary."""


def flag(name, label):
    value = os.environ[name].strip().lower()
    if value not in ("true", "false"):
        raise InputError(f"Set {label} to true or false.")
    return value == "true"


def append(name, text):
    with open(os.environ[name], "a", encoding="utf-8") as stream:
        print(text, file=stream)


def diagnostic(issues):
    """Only fixed guidance, counts and numeric slots may enter Markdown and annotations."""
    details = []
    for kind in ("missing", "duplicate"):
        slots = []
        for issue in issues:
            if match := re.fullmatch(kind + r" shard ([1-9][0-9]{0,3})", issue.partition(":")[0]):
                slots.append(match[1])
        if slots:
            names = ", ".join(slots[:8])
            if len(slots) > 8:
                names += f" and {len(slots) - 8} more"
            noun = "shard" if len(slots) == 1 else "shards"
            details.append(f"{kind.capitalize()} {noun} {names}.")
    for prefix, label in (
        ("missing named suite ", "Missing named suites"),
        ("unexpected suite ", "Unexpected suites"),
        ("missing unsharded report ", "Missing unsharded reports"),
    ):
        count = sum(issue.startswith(prefix) for issue in issues)
        if count:
            details.append(f"{label} ({count}).")
    for issue in issues:
        header = issue.partition(":")[0]
        if re.fullmatch(
            r"(missing test IDs|unexpected test IDs|test IDs on multiple shards) \([0-9]{1,10}\)",
            header,
        ):
            details.append(header[0].upper() + header[1:] + ".")
    return " ".join([*details, guidance(issues)])


def run():
    folder = os.environ["SHARD_FOLDER"]
    raw_total = os.environ["SHARD_TOTAL"]
    suite_plan = os.environ.get("SHARD_SUITE_PLAN", "").splitlines() or None
    if bool(raw_total) == bool(suite_plan):
        raise InputError("Supply exactly one of total or suite-plan.")
    try:
        total = planned_total(raw_total) if raw_total else None
    except ValueError as exc:
        raise InputError(str(exc)) from exc
    run_id = os.environ["SHARD_RUN"] or None
    github_run = os.environ.get("SHARD_GITHUB_RUN") or None
    expect_config = os.environ.get("SHARD_EXPECT_CONFIG") or None
    projects = os.environ.get("SHARD_EXPECT_PROJECT", "").splitlines()
    warn = flag("SHARD_WARN", "warn-only")
    if not folder.strip():
        raise InputError("Set folder to the directory containing the downloaded reports.")
    inventory = os.environ.get("SHARD_INVENTORY") or None
    unique = flag("SHARD_UNIQUE_TESTS", "unique-tests")
    strict = flag("SHARD_STRICT", "strict")
    unsharded = [line for line in os.environ.get("SHARD_UNSHARDED", "").splitlines() if line]
    total, issues = check_plan(
        folder,
        total,
        suite_plan=suite_plan,
        strict=strict,
        expected_run=run_id,
        inventory=inventory,
        unique_tests=unique,
        unsharded=unsharded,
        github_run=github_run,
        expect_config=expect_config,
        expected_projects=projects,
    )
    append("GITHUB_OUTPUT", f"complete={str(not issues).lower()}\nissue-count={len(issues)}")
    label = "Review needed" if issues else "Complete"
    policy = "Warning only" if warn else "Blocking"
    noun = "issue" if len(issues) == 1 else "issues"
    checks = [
        name
        for option, name in (
            (run_id, "producer key"),
            (github_run, "GitHub run"),
            (expect_config, "config"),
            (projects, "project names"),
            (inventory, "inventory"),
            (unique, "one shard per ID"),
        )
        if option
    ]
    mode = "Strict events" if strict or checks or suite_plan or unsharded else "Shard headers"
    unit = "named suite" if suite_plan else "shard"
    plan = f"{total} expected {unit}" + ("" if total == 1 else "s")
    if unsharded:
        plan += f" + {len(unsharded)} unsharded"
    checks = ", ".join([mode, *checks])
    count = f"{len(issues)} {noun}"
    hint = diagnostic(issues) if issues else ""
    summary = (
        "### Playwright shard check\n\n"
        "| Result | Plan | Diagnostics | Policy |\n"
        "| --- | --- | --- | --- |\n"
        f"| **{label}** | {plan} | {count} | {policy} |\n\n"
        f"**Checks**  {checks}"
    )
    if hint:
        summary += f"\n\n{hint}"
    append("GITHUB_STEP_SUMMARY", summary)
    print(f"{label} | {plan} | {count} | {checks} | {policy}")
    for issue in issues[:25]:
        print("  " + issue.replace("##[", "# ["))
    if len(issues) > 25:
        print("Showing 25 issues. Run locally with --json for the full list.")
    if issues:
        print(f"::{'warning' if warn else 'error'}::{hint}")
    return int(bool(issues) and not warn)


if __name__ == "__main__":
    try:
        sys.exit(run())
    except (KeyError, ValueError, OSError) as error:
        print(
            "Invalid action inputs or unavailable files:",
            ascii(str(error)).replace("##[", "# ["),
            file=sys.stderr,
        )
        hint = (
            str(error)
            if isinstance(error, InputError)
            else "Check the Action inputs, download path and file permissions in the step log."
        )
        print(f"::error::Playwright Shard Check could not run. {hint}")
        # Preserve the original error if the runner's summary file is unavailable.
        with suppress(KeyError, OSError):
            append(
                "GITHUB_STEP_SUMMARY", f"### Playwright shard check\n\n**Unable to run**. {hint}"
            )
        sys.exit(2)
