# Lichtblick desktop smoke checks

Two genuine [Lichtblick runs](https://github.com/lichtblick-suite/lichtblick/actions/runs/50475849489) supplied a small suite with a deceptively stable pass count. Replacing the second of two reports with the first preserved all 16 expected outcomes while dropping eight distinct test IDs. Substituting slot 2 from [the other run](https://github.com/lichtblick-suite/lichtblick/actions/runs/50475315067) preserved every ID and outcome. Its merged duration rose from 145 to 472 seconds because the two runs began at different times.

## Workflow and replay

The pinned workflows at the [first checkout](https://github.com/lichtblick-suite/lichtblick/blob/5832a5131df4987b388267f8c26e4429d2fa922c/.github/workflows/ci.yml#L76-L135) and [second checkout](https://github.com/lichtblick-suite/lichtblick/blob/db51eff50761a663ead75494036f864466df094d/.github/workflows/ci.yml#L76-L135) matched byte for byte. The Linux desktop producers use two slots. The [merge job](https://github.com/lichtblick-suite/lichtblick/blob/5832a5131df4987b388267f8c26e4429d2fa922c/.github/workflows/ci.yml#L179-L248) runs even when earlier jobs fail. It flattens the desktop ZIPs and downloads a separate web report.

We verified six outer SHA-256 digests against the GitHub run pages after downloading four blobs and two merged reports via [nightly.link](https://nightly.link/). Each original blob contained only report.jsonl. All four identified Ubuntu 26.04 and Playwright 1.65.2. We preserved inner ZIP names and replayed the desktop merge steps in order on Windows with Node 24.24.0. The installed matching CLI replaced the npx launcher. HTML auto-open was disabled.

~~~sh
npx playwright merge-reports --reporter json ./all-blob-reports-desktop > e2e/reports/desktop/results.json
npx playwright merge-reports --reporter html ./all-blob-reports-desktop
~~~

Both original JSON merges matched all six published stats and every spec ID and status pair. We changed only file selection and names for the other cases. Both native commands exited zero in every case. The checker ran on the fresh inputs before either merge.

| Inputs | Expected | Distinct raw IDs | rc.11 strict | rc.11 pinned |
| --- | ---: | ---: | --- | --- |
| First original | 16 | 16 | Pass | Pass |
| Second original | 16 | 16 | Pass | Pass |
| Omit slot 2 | 8 | 8 | Reject | Reject |
| Copy slot 1 over slot 2 | 16 | 8 | Reject | Reject |
| Replace slot 2 with the other run's slot 2 | 16 | 16 | Reject | Reject |
| Add an extra copy of slot 1 | 24 | 16 | Reject | Reject |
| Supply the whole second set for the first run | 16 | 16 | Pass | Reject |

## Integration

After the desktop download and before the first merge, check the desktop family separately. Derive the intended run ID from the producer job. For this same-run workflow the following command uses recorded metadata without modifying test code.

~~~sh
python playwright-shard-check.pyz all-blob-reports-desktop --total 2 --github-run "$GITHUB_RUN_ID" --expect-config playwright.config.ts
~~~

Use the explicit denominator because the producer hardcodes it in the Playwright command. The published web report has no place in this numbered family. Keep the producer statuses and retain partial results for debugging. These are local replays of public reports. No hosted workflow used the checker in this experiment.
