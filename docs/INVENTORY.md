# Did every selected test report an outcome?

The optional inventory compares a fresh list of expected Playwright test IDs with the distinct IDs on completed attempts across all accepted ZIPs. It runs all strict checks too. Without `--inventory` the checker does no inventory work.

In the [Ubuntu experiment](evidence/INVENTORY-LINUX.md), just one producer excluded EE-004. All four jobs passed and the merger reported 56 passes. Strict mode accepted the reports. The independent plan contained 57 IDs and identified the omission. [Windows results](evidence/INVENTORY-WINDOWS.md) also show why equal counts can hide different tests.

## One-command discovery

**Development build only.** Run `python build.py` in [this checker checkout](https://github.com/Pixel-k/playwright-shard-check/tree/374ff2cde2315cb18b5379c36df8be9706736868). Copy `dist/playwright-shard-check.pyz` to the root of your **trusted** Playwright project. Install its normal dependencies first. For the published rc.16 archive, use the [reporter instructions](#1-list-the-tests-independently).

~~~sh
python playwright-shard-check.pyz --discover plan.json -- --project=chromium
# Run every planned chromium shard and collect the ZIPs in reports/
python playwright-shard-check.pyz reports --total 4 --inventory plan.json
~~~

Omit `-- --project=chromium` to list the default selection. The first command invokes your installed `@playwright/test` with `--list --forbid-only` and a temporary copy of the reporter. This loads project code. Stop on an error. Discovery requires a new output path and at least one test. The second command only reads files. In CI, send the plan to the merge job separately and set `inventory: plan.json`.

After `--` you can pass file filters, `--config`, `--project`, `--grep`, `--grep-invert`, `--repeat-each`, `--no-deps`, `--test-list` and `--test-list-invert` where supported by your Playwright version. Match the producer's selection and use `--forbid-only` there too. Leave off `--shard`. If selection depends on a custom reporter, use the manual method below. For unsharded jobs, [add `--suite NAME.zip`](NAMED-SUITES.md#generate-a-plan-from-discovery).

## 1. List the tests independently

Copy [src/inventory.cjs](../src/inventory.cjs) into your Playwright project as `./inventory.cjs` for the commands below. If you downloaded just the Python archive, run this once in the Playwright project to extract its matching reporter. It refuses to overwrite an existing file.

~~~sh
python playwright-shard-check.pyz --export-reporter inventory.cjs
~~~

Use the same checkout, Playwright version, working directory, configuration, projects, dependency settings, grep, file selection and repeat count as the producers. Omit `--shard`. Generate the plan in a trusted test environment before running the shards. [Playwright discovery](https://playwright.dev/docs/test-cli) loads project code even in list mode. The checker itself only reads data.

**Check for focused tests.** In our Playwright 1.66.1 trial, `--list` included a case that execution omitted because another case used `test.only`. The inventory flagged one missing ID. Pass [`--forbid-only`](https://playwright.dev/docs/test-cli) during both discovery and execution in CI, or enable `forbidOnly` in your config. To select a deliberate subset, use matching project, file and grep filters on both commands.

**Preserve selection logic.** A command-line `--reporter` replaces configured reporters. If a `preprocess` reporter filters tests, include it during discovery too. For example, use `--reporter=./filter.cjs,./inventory.cjs` and verify the selected IDs. Carry the same selection logic into execution.

In Bash, create a new file in a clean checkout.

~~~bash
set -e
SHARDCHECK_INVENTORY=plan.json npx --no-install playwright test --forbid-only --list --reporter=./inventory.cjs
~~~

In PowerShell, clear the variable after discovery.

~~~powershell
$env:SHARDCHECK_INVENTORY = 'plan.json'
try {
    npx --no-install playwright test --forbid-only --list --reporter=./inventory.cjs
    if ($LASTEXITCODE -ne 0) { throw 'Discovery failed' }
} finally {
    Remove-Item Env:SHARDCHECK_INVENTORY
}
~~~

Generate once per run and suite. Use a new path every time. The reporter rejects a preexisting file, sharded discovery, empty selection, discovery failure and write errors. Always stop if discovery fails. A previous file may still exist. Without a destination variable the reporter writes JSON to stdout. Prefer the file option so console output from the project cannot corrupt the plan.

## 2. Check before merging

Run the normal sharded jobs with the blob reporter enabled alongside any [existing reporters](evidence/CTRF.md). Avoid a producer CLI reporter override if you still need their output. Keep the plan separate from the reports, then download it into the merge job. The checker does not need Node.

~~~sh
python playwright-shard-check.pyz reports --total 4 --inventory plan.json
~~~

For source use `python src/shardcheck.py` instead. Add `--json` for machine output or `--run-id` to pin the producer key. The Action accepts `inventory: plan.json` under `with`. Use a literal file path. An empty Action input disables inventory checking. The [pilot](../.github/workflows/pilot.yml) transports a separate plan and deliberately runs a mismatched filter as a negative control.

## 3. Interpret a mismatch

If discovery reports **duplicate test IDs**, rename ambiguous tests or projects and rerun discovery and the producers. With two tests titled `case` and `case (repeat:1)`, Playwright's `--repeat-each=2` can assign four cases only three distinct IDs. An omitted execution can then go undetected even with `--unique-tests`. The rc.16 reporter rejects that selection before writing a plan. When [upgrading](PRERELEASE.md#upgrade-from-rc15), replace the reporter in the producer project too. Retries of the same case during execution remain valid.

| Observation | Likely explanations |
| --- | --- |
| Missing IDs only | A job filtered its tests, setup failed, fail-fast stopped execution or events were lost |
| Unexpected IDs only | Discovery was narrower than the actual run |
| Both, especially many | Compare revisions, versions, project names, working directories, selectors and repeat settings |
| ZIP or run errors only | Fix those first. An invalid report set suppresses secondary inventory diagnostics |

Exit 0 means the ID sets match and the selected structural checks passed. Exit 1 means report or coverage issues. Exit 2 means invalid input, including an unreadable or malformed inventory. Each discrepancy category shows a count and up to five sorted example IDs. The Action's issue count counts diagnostics, not tests.

Look up an example ID against the discovery checkout. Run locally because lookup prints the relative source location and test title. Unset `SHARDCHECK_INVENTORY` first. Use the producer checkout for an unexpected ID.

~~~bash
SHARDCHECK_FIND_ID='paste-an-id-here' npx --no-install playwright test --forbid-only --list --reporter=./inventory.cjs
~~~

## When each test should belong to one shard

~~~sh
python playwright-shard-check.pyz reports --total 4 --inventory plan.json --unique-tests
~~~

The Action accepts `unique-tests: 'true'` alongside `inventory: plan.json`. Using either form without an inventory is an input error. For each repeated expected ID, the checker records the first two distinct slots encountered in filename order. It prints up to five examples. Retries inside one shard remain valid. Unknown IDs are already errors and appear only in the unexpected category.

Leave this off if multiple shards intentionally run a setup project, teardown or other shared tests. The option applies to **every** ID in the plan. Compare the filters, test order and revision used by each producer if [two shards claim the same case](evidence/COMPARISON.md).

## Coverage limits

- A passed, failed, skipped, timed-out or interrupted result supplies a test ID. A known skip with an outcome counts. A test that never produced an outcome cannot count. Preserve test job exit statuses.
- By default, multiple attempts or repeated setup executions with the same ID count once. This checks suite-wide membership, not per-shard allocation, execution frequency or outcomes. Repeated IDs cannot substitute for a different missing ID.
- If intentional early stopping is common, start in warning mode. [The edge-case probes](evidence/INVENTORY-EDGES.md) measured legitimate causes of missing outcomes. An inventory mismatch alone does not establish artifact loss.
- A stale or incorrectly filtered plan can agree with an equally wrong run. Keep the plan independent of the reports, scope artifacts to one run and verify the same selection on both sides.
- Version 1 manifests are JSON objects with `version` equal to integer 1 and a nonempty `tests` array of nonblank ID strings of at most 512 characters. Repeated IDs collapse. Maximum file size is 32 MiB. The reporter includes no test titles or paths in the manifest. Treat identifiers as project data.
- Only inventory mode retains ID membership across ZIPs. The strict reader records completed IDs during its existing event pass. It never extracts attachments or rereads a ZIP for coverage.
