# Integrating a merge job

## Producer checklist

**First confirm that every planned producer uploads a report.** A workflow that saves ZIPs only on failure deliberately creates partial sets. Keep those merges diagnostic, or change the upload policy before enabling a full-set gate. [Tiptap and eShop](evidence/ADOPTION-16.md#numbered-shards) illustrate two different policies. For a dynamic matrix, pass the count selected by the planner. When it schedules zero jobs, skip the check and merge together. Never derive `total` from the downloads.

1. Give every test job a distinct slot and use the same total for the entire family. Keep test jobs required and consider `strategy.fail-fast: false` so a failing test does not cancel the other reporters.
2. Enable the [blob reporter](https://playwright.dev/docs/test-reporters#blob-reporter). Upload even on test failure with `if: ${{ !cancelled() }}` and set `if-no-files-found: error`. The [pilot workflow](../.github/workflows/pilot.yml) exercises two jobs and a native merge.
3. Set a unique artifact name **and** a unique internal ZIP filename per shard. Flattening downloads can overwrite identically named files. Use `PLAYWRIGHT_BLOB_OUTPUT_NAME` with a lowercase `.zip` extension.
4. Select the family with [download-artifact](https://github.com/actions/download-artifact) using a narrow pattern and `merge-multiple: true`. Keep undeclared setup reports, different browsers run as separate matrices, environments and old attempts separate.
5. Check the fresh directory before merge. The checker rejects subdirectories, symlinks and uppercase ZIP extensions. Ordinary non-ZIP files are ignored. A second native merge can leave resources behind. Start fresh for a rerun.

## Different test roots on Windows and Linux

A complete set can still fail the [native merge](https://playwright.dev/docs/test-sharding#merge-reports-cli) if its producers recorded different test directories. We combined a Windows slot and an Ubuntu slot from the same suite. The independently discovered inventory matched all 12 IDs. Playwright 1.66.1 rejected the different roots on both systems.

Provide the common test directory **in the merge checkout**. For example, save `merge.config.cjs` next to a directory named `tests`.

~~~js
module.exports = { testDir: './tests' }
~~~

~~~sh
npx --no-install playwright merge-reports --config merge.config.cjs --reporter=html reports
~~~

Use a fresh copy of the report ZIPs if an earlier merge left extracted files behind. This restored all 12 outcomes on both systems. The checker's `--expect-config` verifies the producer config string. It does not change how Playwright resolves test paths.

## Browser families that share a config

If project names distinguish your matrices, [check those names directly](ACTION.md#dynamic-matrices-and-project-names) on the development build. A [real swap trial](evidence/CROSS-MATRIX-17.md) shows why checking the slot, run and config alone can miss a substitution.

[Element Call and JupyterLab](evidence/ELEMENT-JUPYTERLAB.md) both record the same config and GitHub run for multiple families. Download each family into its own directory before flattening. Run discovery with the same project selection as its producers, omitting the shard argument. Use a distinct, fresh output path per family.

~~~sh
SHARDCHECK_INVENTORY=chromium.json npx --no-install playwright test --forbid-only --list --project=chromium --reporter=./inventory.cjs
python playwright-shard-check.pyz chromium-reports --total 2 --inventory chromium.json
~~~

This example assumes the Chromium family has two slots and the reporter was exported to the current directory. Check the effective plan before adapting it. For a shared setup dependency, omit `--unique-tests`. A producer key that includes the family name also detects swaps across suites.

### Several numbered groups in one merge

The [rc.16 trials](evidence/ADOPTION-16.md#when-a-same-slot-swap-passes) showed why the same slot number can hide a swap. If the matrix calls its grouping key `layer`, use the same layer value in the producer and its corresponding validation job.

1. Give each producer a unique artifact name, such as `blob-report-react-1`. Download only that layer into an empty directory. A pattern such as `blob-report-react-*` also matches `blob-report-react-strict-1`. Prefer an unambiguous delimiter, for example `blob-react-slot-1` and `blob-react-strict-slot-1`, with a selector of `blob-react-slot-*`.
2. Check each directory with that layer's own planned total. Pass an [independent inventory](INVENTORY.md) or set `SHARDCHECK_RUN` to `${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.layer }}` in the producer job, record it [in Playwright metadata](#detect-stale-reports), and supply the same expected value as `run-id` in the corresponding check.
3. If the final HTML combines layers, collect their ZIPs only after checking each group. Preserve globally unique ZIP filenames so flattening does not overwrite a report.

## Preserve existing reports

Add blob to the configured [reporter list](https://playwright.dev/docs/test-reporters#multiple-reporters). In the [CTRF experiment](evidence/CTRF.md), using the producer flag `--reporter=blob` replaced other configured reporters. Use the inventory override on the independent discovery command only. Keep HTML, XML and CTRF artifacts outside the flat ZIP folder.

## Use metadata already in the ZIP

When the producers record their GitHub run and config, the checker can verify both without a custom reporter or a producer change. Inspect one trusted numbered ZIP from each suite. This example reads only the first two lines and does not extract files.

~~~python
import json
from zipfile import ZipFile

with ZipFile("report-1.zip") as archive, archive.open("report.jsonl") as stream:
    stream.readline(65537)
    config = json.loads(stream.readline(8388609))["params"]["config"]
    print(config.get("configFile"))
    print(((config.get("metadata") or {}).get("ci") or {}).get("buildHref"))
~~~

For a job merging artifacts from its own run, use the producer's numeric run ID. For a downstream workflow, supply the original producer run ID instead. The following uses an observed [Home Assistant](evidence/HOME-ASSISTANT-COOLIFY.md) app configuration.

~~~sh
python playwright-shard-check.pyz reports --total 4 --github-run "$GITHUB_RUN_ID" --expect-config playwright.app.config.ts
~~~

~~~yaml
with:
  folder: reports
  total: '4'
  github-run: ${{ github.run_id }}
  expect-config: playwright.app.config.ts
  warn-only: 'true'
~~~

Both inputs are optional. Either enables strict mode. A missing value in a report fails the corresponding requested check. A blank Action input leaves that check disabled. `--expect-config` compares the recorded string, including relative path segments, with equivalent slash directions. It never reads the config file and cannot distinguish projects sharing one config. [Inventory](INVENTORY.md) or a custom suite key can distinguish those projects. All ZIPs must match the expected GitHub run, including required setup ZIPs. To separate retries of the same run, use the attempt-specific key below.

## Detect stale reports

The default mode checks slot numbers only. Strict mode rejects inconsistent run keys, including a tagged report alongside an untagged report. A completely stale set can still agree internally. Pin the exact expected key with `--run-id` or the Action's `run-id`. Add a shared key at workflow scope. Use a fixed suffix per family. Every producer and the validator must receive the same value.

```yaml
env:
  SHARDCHECK_RUN: ${{ github.run_id }}-${{ github.run_attempt }}-web
```

In your Playwright configuration, merge this field with any existing metadata.

```ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  reporter: 'blob',
  metadata: { shardcheckRun: process.env.SHARDCHECK_RUN },
});
```

Pass `run-id: ${{ env.SHARDCHECK_RUN }}` to the Action. In Bash use the command below to reject an empty environment variable before checking.

```sh
python playwright-shard-check.pyz reports --total 4 --run-id "${SHARDCHECK_RUN:?missing run key}"
```

An empty `run-id` disables custom key pinning. Strict mode still compares recognized [GitHub run URLs](FORMAT.md#github-run-identity). Use the workflow-level expression above and verify the value is set. The ID is public metadata. Never put credentials in it. This check compares strings and cannot prevent forged reports.

**Retries matter.** For a worked example that keeps the latest execution of each slot, see [dynamic matrices and partial reruns](RERUNS.md). Re-running only failed matrix jobs increments the attempt for those slots. The example deliberately rejects mixtures. Rerun the entire family to require one attempt. If your team intentionally combines attempts, select the desired artifact for each slot explicitly and use a shared run-and-family key without the attempt. You then lose attempt isolation. Test retries inside a single Playwright invocation are independent of GitHub job retries.

## Named suites without numbered shards

Use `suite-plan: suite-plan.json` in place of `total` when the entire merge consists of named jobs. Preserve artifact identities during staging. The [plan guide](NAMED-SUITES.md) covers shared browser files, filtered attempts and warning mode. See [OpenObserve](evidence/OPENOBSERVE-PLAN.md) for a full staging example.

To catch omissions inside a present file, [generate per-job test IDs](NAMED-SUITES.md#check-individual-tests) before executing the tests. Include dependencies and teardown in every job that needs them. For a publishing job reading an earlier run, pin the [source run](evidence/ELLA.md) and its corresponding discovery plan.

## Setup and other unsharded reports

List required filenames under `with`, one per line. The CLI equivalent is `--total 8 --unsharded report-setup.zip --unsharded report-auth.zip`.

~~~yaml
with:
  total: '8'
  unsharded: |
    report-setup.zip
    report-auth.zip
  warn-only: 'true'
~~~

Use the workflow plan to decide which files are required. Inferring the list from downloaded files hides missing uploads. For optional jobs without a reliable plan, check the numbered family in a separate directory. Give each producer its own filename before flattening. The checker cannot recover a ZIP overwritten during download. See [Gutenberg](evidence/GUTENBERG.md) for a real example.

## Partial reports

The Action defaults to blocking. In warning mode, issues produce a warning and `complete=false`, with the total number of diagnostics in `issue-count`. Configuration and I/O failures still fail the step. Only merge partial results for debugging in a separate step, after checking there is at least one usable ZIP. Label any such output partial. Never let a partial merge replace a failed producer job.

| Symptom | First thing to inspect |
| --- | --- |
| Missing slot | Producer failure before upload, cancellation, expired artifact, or download pattern |
| Duplicate and missing together | A copied ZIP, overlapping attempts, or a shard index reused in the matrix |
| Missing shard metadata | An unsharded setup job or project sent to the same folder |
| Missing onEnd | Incomplete reporter stream. Recreate the report before retrying the merge |
| Missing test IDs | Compare the intended selection with the producing jobs, including focused tests, failed dependencies and fail-fast. [Look up one ID](INVENTORY.md#3-interpret-a-mismatch) locally. |
| Missing onTestEnd | The report ended with an open attempt. Inspect the cited start line and the original producer job before rerunning it |
| No matching onTestBegin | A step, result or attachment refers to an inactive attempt. Check the producer version and whether the stream was edited |
| Mismatched run | Compare producer metadata and the selected run, attempt and suite |
| Nested directory | Check artifact flattening and use a new folder before each native merge |

Use `--json` locally for the full diagnostic list. The Action prints at most 25 issues and keeps filenames out of the Markdown summary.
