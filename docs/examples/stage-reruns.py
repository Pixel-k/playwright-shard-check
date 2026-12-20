"""Stage the latest *executed* attempt per numbered slot. See docs/RERUNS.md."""

import argparse
import json
import os
import re
import shutil
from pathlib import Path


def artifact_name(slot, attempt):
    return f"blob-report-{slot}-attempt-{attempt}"


def latest_jobs(pages, total, run, current):
    """Read gh api --paginate --slurp output from the list-jobs endpoint."""
    if not isinstance(pages, list) or not pages or not 1 <= total <= 256:
        raise ValueError("expected job history and a matrix width from 1 to 256")
    jobs = [job for page in pages for job in page["jobs"]]
    if any(page["total_count"] != len(jobs) for page in pages) or len(
        {job["id"] for job in jobs}
    ) != len(jobs):
        raise ValueError("incomplete or overlapping history; fetch all pages again")
    latest = {}
    seen = set()
    executed = set()
    for job in sorted(jobs, key=lambda row: row["run_attempt"]):
        attempt = job["run_attempt"]
        if job["run_id"] != run or type(attempt) is not int or not 1 <= attempt <= current:
            raise ValueError("job history does not match this run")
        name = job["name"]
        if not re.match(r"Playwright tests [0-9]", name):
            continue
        match = re.fullmatch(r"Playwright tests ([1-9][0-9]*) / ([1-9][0-9]*)", name)
        if not match:
            raise ValueError("expected job names like Playwright tests 1 / 4")
        slot, width = map(int, match.groups())
        if job["status"] != "completed":
            raise ValueError("producer is not finished; wait for the whole matrix")
        artifact = artifact_name(slot, attempt)
        if width != total or slot > total or artifact in seen:
            raise ValueError("ambiguous slot or changed matrix width; use a fresh run")
        seen.add(artifact)
        # During partial reruns GitHub may copy completed jobs into the new attempt.
        # The copied job ID was created *after* the execution finished. Only reuse
        # the previous attempt if the execution record also matches it exactly.
        if job["completed_at"] < job["created_at"]:
            previous = latest.get(slot)
            fields = ("started_at", "completed_at", "runner_id", "conclusion", "steps")
            if (
                not previous
                or not job["steps"]
                or not job["runner_id"]
                or any(job[key] != previous[key] for key in fields)
            ):
                raise ValueError("cannot confirm carried job; rerun the whole matrix")
            continue
        executed.add(artifact)
        latest[slot] = job
    if len(latest) != total or not any(job["run_attempt"] == current for job in jobs):
        raise ValueError("missing planned jobs or stale history; check job names and pagination")
    return {slot: job["run_attempt"] for slot, job in latest.items()}, executed


def stage(args):
    latest, known = latest_jobs(
        json.loads(args.jobs.read_bytes()),
        args.total,
        int(os.environ["GITHUB_RUN_ID"]),
        int(os.environ["GITHUB_RUN_ATTEMPT"]),
    )
    if any(path.name not in known for path in args.downloads.iterdir()):
        raise ValueError("unexpected artifact; check the download pattern and job history")
    args.output.mkdir()
    for slot, attempt in sorted(latest.items()):
        folder = args.downloads / artifact_name(slot, attempt)
        if not folder.exists():
            print(f"Missing shard {slot} from attempt {attempt}")
            continue
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError(f"expected an artifact directory for {folder.name}")
        files = list(folder.iterdir())
        if len(files) != 1:
            raise ValueError(f"expected one regular ZIP in {folder.name}")
        report = files[0]
        if report.is_symlink() or not report.is_file() or report.suffix != ".zip":
            raise ValueError(f"expected one regular ZIP in {folder.name}")
        with (args.output / report.name).open("xb") as dest, report.open("rb") as src:
            shutil.copyfileobj(src, dest)
        print(f"Staged shard {slot} from attempt {attempt}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--total", type=int, required=True)
    for arg in ("--jobs", "--downloads", "--output"):
        parser.add_argument(arg, type=Path, required=True)
    try:
        stage(parser.parse_args())
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        parser.error(str(error))
