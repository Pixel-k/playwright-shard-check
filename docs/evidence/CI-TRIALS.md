# Integration trials with published CI artifacts

We downloaded **35 public artifacts from seven GitHub Actions runs**, verified their outer ZIP digests against GitHub's artifact metadata and replayed the merge steps locally. The [manifest](CI-ARTIFACTS.txt) lists run IDs, commits, artifact names, IDs and digests. Downloads used [nightly.link](https://nightly.link/). Artifacts can expire. No source project installed the checker as part of this experiment.

## Which jobs would benefit?

| Project and run | What the existing job does | Controlled change that the merge accepted | Smallest integration |
| --- | --- | --- | --- |
| [Grafana](https://github.com/grafana/grafana/actions/runs/50455572133) | [Checks for a nonempty directory](https://github.com/grafana/grafana/blob/246c8ee7d84f8fd14b1e314eacb0486c04e47e17/.github/workflows/pr-e2e-tests.yml#L222-L243) before generating HTML | Losing slot 2 left 805 of 913 distinct reported IDs. Duplicating slot 1 in its place left the same 805 IDs and raised the expected count from 898 to 899. | Use `blobs --total 8 --strict` after download with the same job condition. |
| [Supabase Studio](https://github.com/supabase/supabase/actions/runs/50558680536) | [Uses 62:38 weights](https://github.com/supabase/supabase/blob/60f9678b5923e9646358966374f5defa93bfbad1/.github/workflows/studio-e2e-test.yml#L155-L162) and [merges JSON and HTML](https://github.com/supabase/supabase/blob/60f9678b5923e9646358966374f5defa93bfbad1/.github/workflows/studio-e2e-test.yml#L189-L197) | Losing slot 2 removed the only flaky result. Replacing it with slot 1 increased the expected count from 257 to 324. | Use `e2e/studio/blob-report --total 2 --strict`. No assumption of equal load. |
| [Nextcloud](https://github.com/nextcloud/server/actions/runs/50548643304) | [Combines setup with numbered artifacts](https://github.com/nextcloud/server/blob/824e1d369cf5f734a5393d360c52dd905e93a183/.github/workflows/playwright.yml#L329-L379) | Replacing slot 2 raised the expected count from 478 to 508 while losing 46 distinct IDs. | Use `all-blob-reports --total 8 --unsharded report-setup.zip` in the same directory as the native merge. |
| [WordPress Gutenberg](GUTENBERG.md) | Publishes a combined artifact with eight numbered ZIPs and report.zip in this run | The numbered-only merge gained 21 expected outcomes after losing 400 original results. | Use `test/e2e/all-blob-reports --total 8 --unsharded report.zip` when the ninth report is required. Otherwise check the numbered subset separately. |
| [Penpot](PENPOT.md) | Uses a configurable shard matrix | Substituting slot 2 from another run of the same PR preserved all 392 IDs. | Use `frontend/all-blob-reports --total 4 --strict` for these default runs. Pass the effective count on overrides. |

Each command above gives the arguments to `python playwright-shard-check.pyz`. The original reports passed. We introduced every omission, substitution and duplicate locally. These controls establish where a check can help. They do not establish that a team experienced these failures.

## Method

For Grafana, Supabase and Nextcloud, we recreated the download paths and selected artifacts from the same run using the patterns in the linked workflows. We kept the original internal filenames and reviewed both merge configs. On Windows with Node 24.24.0, we used the installed Playwright CLIs matching the versions in the blobs. This replaced the npx launcher in each command. We disabled auto-open and checked for a generated HTML report. For each control we used a fresh directory. We removed the second numbered ZIP or replaced its contents with a copy of the first. All nine native merges exited zero.

~~~sh
# Grafana, Playwright 1.65.2
npx playwright merge-reports --reporter html ./blobs
# Supabase, Playwright 1.65.1
npx playwright merge-reports --config=e2e/studio/playwright.merge.config.ts -- e2e/studio/blob-report
# Nextcloud, Playwright 1.66.0
npx playwright merge-reports --config tests/playwright/merge.config.ts --reporter html,github ./all-blob-reports
~~~

For Grafana and Nextcloud we ran a separate JSON merge on fresh copies for statistics. For Supabase we used the configured JSON output. We used the native JSON `stats.expected` field for expected counts. Distinct IDs are the union of IDs from onTestEnd. Shared dependencies and retries may repeat IDs. Avoid enabling unique ownership by default. No upstream test checkout or independent discovery was required for these three comparisons.

## rc.10 validation

The CLI and Action adapter each passed 20 checks on Windows and Ubuntu under WSL. We invoked the actual Action shell block on Linux and its Python entry point on Windows. We verified exit codes, diagnostics and the complete output. We did not execute GitHub's hosted artifact service, rerun the original producers or submit workflow changes.

- Three original sets plus six loss and duplicate controls for Grafana, Supabase and Nextcloud. An additional Nextcloud control omitted setup.
- Gutenberg's combined set, isolated numbered set and two numbered fault controls. The combined set now passes in place when report.zip is required.
- Three intact Penpot runs, one missing shard, one duplicate and one mixed run. Strict mode now rejects the mixed case using the GitHub run URL already in the reports.

To repeat the download, find an unexpired public artifact ID in the manifest, use `https://nightly.link/OWNER/REPO/actions/artifacts/ID.zip` and verify its SHA-256 against GitHub's metadata. Inspect the outer archive before copying the inner ZIPs. Use only trusted reports for native merges and work in an isolated checkout. The checker never extracts the ZIPs itself.
