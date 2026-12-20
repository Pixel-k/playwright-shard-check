# Can a blob check coexist with CTRF reporting?

Yes. On Ubuntu 26.04.1 under WSL, the Playwright blob and CTRF reporters produced both outputs for each shard. The checker accepted all six complete selections, including the intentionally failing ones. An unedited re-run of just one shard silently dropped a duplicate-title case. Both producers and native merge still exited zero. Inventory comparison identified the missing ID.

## What ran

The [CTRF reporter integration spec](https://github.com/ctrf-io/playwright-ctrf-json-reporter/blob/53dec44a15055bf59212e82ba756027e3616c475/tests/integration/fixtures/outcomes.spec.js) and its [conformance spec](https://github.com/ctrf-io/playwright-ctrf-json-reporter/blob/53dec44a15055bf59212e82ba756027e3616c475/tests/standard/conformance/integration/fixtures/cases.spec.js) ran unchanged in a disposable project with Linux Node 24.24.0, Playwright Test 1.66.1, playwright-ctrf-json-reporter 0.4.0, Python 3.14.4 and the rc.8 checker followed by rc.9 verification on Windows and Linux. These are real upstream browser-free fixtures with controlled successes and failures. We used a local runner config and the published reporter package. This tests integration feasibility and provides no evidence of maintainer endorsement or actual adoption.

| Selection | Unique planned IDs | Native JSON expected / skipped / unexpected / flaky | Inventory + unique exit |
| --- | ---: | --- | ---: |
| workers-and-distinct-cases | 4 | 4 / 0 / 0 / 0 | 0 |
| outcomes.spec.js | 5 | 2 / 1 / 1 / 1 | 0 |
| timeout-and-hooks | 4 | 0 / 0 / 4 / 0 | 0 |
| multiple-retries | 5 | 1 / 0 / 2 / 2 | 0 |
| all-skipped | 1 | 0 / 1 / 0 / 0 | 0 |
| configured-fields | 1 | 1 / 0 / 0 / 0 | 0 |
| workers-and-distinct-cases, changed shard 2 only | 4 | 3 / 0 / 0 / 0 | 1 |

The six original selections covered 20 distinct IDs. Both one-test selections had a valid empty second shard. Each of the 12 producer jobs wrote both a ZIP and CTRF JSON. Keep producer exit codes required. For example, the intentional timeout and hook failures made both producers exit 1 even though all four outcomes arrived.

## Reproduction and integration notes

Put the two linked specs into tests/ in a fresh ESM project. Use the indicated dependency versions and the checker reporter in the project root. This local playwright.config.cjs kept both reporters active.

~~~js
module.exports = {
  testDir: './tests',
  fullyParallel: true,
  workers: 2,
  retries: 1,
  reporter: [
    ['blob'],
    ['playwright-ctrf-json-reporter', { outputDir: 'reports', outputFile: 'summary.json' }]
  ]
}
~~~

For the duplicate-title selection, set scenario.json to `{"mode":"workers-and-distinct-cases"}`. The test titles repeat across two groups and map to the same source line. In a clean shell, collect an unsharded inventory and preserve each ZIP and CTRF file separately.

~~~bash
set -eu
export CI=1
mkdir intact drift
SHARDCHECK_INVENTORY=plan.json npx --no-install playwright test cases.spec.js --list --reporter=./inventory.cjs
for slot in 1 2; do
  npx --no-install playwright test cases.spec.js --shard="$slot/2"
  cp blob-report/*.zip "intact/$slot.zip"
  cp reports/summary.json "ctrf-$slot.json"
done
cp intact/1.zip drift/
npx --no-install playwright test cases.spec.js --shard=2/2 --grep-invert 'group-two duplicate title row 2'
cp blob-report/*.zip drift/2.zip
python3 playwright-shard-check.pyz intact --total 2 --inventory plan.json --unique-tests
python3 playwright-shard-check.pyz drift --total 2 --strict
python3 playwright-shard-check.pyz drift --total 2 --inventory plan.json --unique-tests
~~~

The last command should exit 1. The missing ID was `8f59fbb97965575f41e0-a46b737ca5c5465eeedb`. Lookup with SHARDCHECK_FIND_ID resolved it to cases.spec.js line 66, group-two, duplicate title row 2. Merge a separate copy of the ZIPs using Playwright's JSON reporter to see three passes. For the other conformance modes use their names in scenario.json and add `--retries=2` during execution. Run outcomes.spec.js by its own filename with one retry.

**Adoption friction.** An extra control passed two tests with `--reporter=blob` but produced no CTRF JSON, because the CLI flag overrode the configured reporters. Add blob to the existing reporter array and use CLI override only during discovery. Save the JSON immediately after each shard or set separate output directories.
