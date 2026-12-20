"""Run the copyable staging helper with the job history format returned by gh api."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HELPER = Path(__file__).resolve().parents[1] / "docs/examples/stage-reruns.py"


class RerunTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "reports"
        self.jobs = []
        self.producer(1, 1)
        self.producer(2, 1)
        self.producer(2, 2, upload=False)

    def producer(self, slot, attempt, upload=True):
        self.jobs.append(
            dict(
                id=len(self.jobs) + 1,
                name=f"Playwright tests {slot} / 2",
                run_id=42,
                run_attempt=attempt,
                status="completed",
                conclusion="success",
                created_at=f"2026-12-20T04:{48 + attempt}:26Z",
                started_at=f"2026-12-20T04:{48 + attempt}:32Z",
                completed_at=f"2026-12-20T04:{48 + attempt}:39Z",
                runner_id=1000000121,
                steps=[{"name": "Upload blob report", "conclusion": "success"}],
            )
        )
        if upload:
            self.upload(slot, attempt)

    def upload(self, slot, attempt):
        path = self.root / "downloaded" / f"blob-report-{slot}-attempt-{attempt}"
        path.mkdir(parents=True)
        (path / f"report-{slot}.zip").write_text(str(attempt))
        return path

    def stage(self, total=2):
        pages = [
            {"total_count": len(self.jobs), "jobs": rows} for rows in [self.jobs[2:], self.jobs[:2]]
        ]
        (self.root / "jobs.json").write_text(json.dumps(pages))
        return subprocess.run(
            [
                sys.executable,
                str(HELPER),
                "--total",
                str(total),
                "--jobs",
                "jobs.json",
                "--downloads",
                "downloaded",
                "--output",
                "reports",
            ],
            cwd=self.root,
            env={**os.environ, "GITHUB_RUN_ID": "42", "GITHUB_RUN_ATTEMPT": "2"},
            capture_output=True,
            text=True,
            timeout=15,
        )

    def test_missing_upload_never_reuses_the_previous_attempt(self):
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([p.name for p in self.output.iterdir()], ["report-1.zip"])
        self.assertIn("Missing shard 2", result.stdout)

    def test_github_reissues_a_carried_job_with_a_new_id_and_attempt(self):
        # Observed on GitHub run 50582690630. The execution finished before the new ID existed.
        copied = {**self.jobs[0], "id": 4, "run_attempt": 2, "created_at": "2026-12-20T04:50:19Z"}
        self.jobs.append(copied)
        self.upload(2, 2)
        copied["runner_id"] += 1
        self.assertEqual(self.stage().returncode, 2, "unverified copy must fail closed")
        copied["runner_id"] -= 1
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.output / "report-1.zip").read_text(), "1")
        self.assertEqual((self.output / "report-2.zip").read_text(), "2")

    def test_installer_job_outside_numbered_matrix_is_ignored(self):
        self.jobs.append({**self.jobs[0], "name": "Playwright tests for installer", "id": 4})
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_only_latest_completed_attempts_can_supply_reports(self):
        self.upload(2, 2)
        self.jobs[-1]["status"] = "in_progress"
        self.assertEqual(self.stage().returncode, 2)
        self.assertFalse(self.output.exists())

    def test_a_failed_rerun_can_supply_its_own_diagnostic_report(self):
        self.jobs[-1]["conclusion"] = "failure"
        self.upload(2, 2)
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.output / "report-1.zip").read_text(), "1")
        self.assertEqual((self.output / "report-2.zip").read_text(), "2")
        self.assertEqual(self.stage().returncode, 2, "must reject a stale destination")

    def test_changed_matrix_and_incomplete_history_are_rejected(self):
        self.assertEqual(self.stage(total=0).returncode, 2)
        self.assertEqual(self.stage(total=3).returncode, 2)
        self.jobs[0]["name"] = "Playwright tests 1 / 3"
        self.assertEqual(self.stage().returncode, 2)
        self.jobs[0]["name"] = "Playwright tests 1 / 2"
        self.jobs[0]["run_id"] = 41
        self.assertEqual(self.stage().returncode, 2)
        self.jobs[0]["run_id"] = 42
        self.jobs.pop()
        self.assertEqual(self.stage().returncode, 2, "no records for the current attempt")
        self.assertFalse(self.output.exists())

    def test_two_reports_cannot_overwrite_each_other(self):
        path = self.upload(2, 2)
        (path / "report-2.zip").rename(path / "report-1.zip")
        self.assertEqual(self.stage().returncode, 2)
        self.assertEqual((self.output / "report-1.zip").read_text(), "1")

    def test_duplicate_execution_in_one_attempt_is_ambiguous(self):
        self.producer(2, 2, upload=False)
        self.assertEqual(self.stage().returncode, 2)
        self.assertFalse(self.output.exists())

    def test_unrecorded_slot_retry_cannot_silently_fall_back(self):
        self.upload(1, 2)
        result = self.stage()
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.output.exists())

    def test_a_carried_job_cannot_authorize_a_new_upload(self):
        self.jobs.append(
            {**self.jobs[0], "id": 4, "run_attempt": 2, "created_at": "2026-12-20T04:50:19Z"}
        )
        self.upload(1, 2)
        result = self.stage()
        self.assertEqual(result.returncode, 2)
        self.assertIn("unexpected artifact", result.stderr)
        self.assertFalse(self.output.exists())
