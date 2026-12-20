# When an inventory mismatch matters

Use `--inventory` when every selected test should have at least one reported outcome. A skipped result counts. A test with no result does not. If your CI intentionally stops on the first failure, use `--strict` alone for artifact checks and treat the inventory comparison as a separate diagnostic.

**Before re-downloading artifacts**, check the setup project's result, early stopping and the discovery command. Both ZIPs can be intact while a failed dependency prevents every primary test from starting. A narrower grep on either side can look like lost or unexpected tests.

## Evidence from two real shards

Ran the bundled reporter with unsharded `--list`, then compared both Playwright blob ZIPs with `shardcheck.py --total 2 --inventory`. The tests used Node 24.24.0 on Windows without browser fixtures. Each cell shows the checker outcome for one pair of ZIPs.

| Discovery and shard selection | 1.44.1 | 1.55.0 | 1.66.1 |
|---|---|---|---|
| Both select `keep` | Pass, 25 IDs | Pass, 25 IDs | Pass, 25 IDs |
| Both select `keep ok` | Pass, 5 IDs | Pass, 5 IDs | Pass, 5 IDs |
| List `keep`, run `keep ok` | 20 missing | 20 missing | 20 missing |
| List `keep ok`, run `keep` | 20 unexpected | 20 unexpected | 20 unexpected |
| Both select `keep`, setup throws | 24 missing | 24 missing | 24 missing |
| Both select `keep`, stop on first failure, no retries | 14 missing | 14 missing | 16 missing |

All mismatches exited 1. Early-stop counts describe these runs and can change with scheduling. On all three versions, accidental `--list --shard=1/2`, a thrown import error and an empty selection with `--pass-with-no-tests` each made the reporter exit 1 without emitting a manifest on stdout.

Use a new manifest path and stop if discovery fails. In a control run with an uncaught reporter write error, Playwright 1.44.1 and 1.55.0 printed the error but exited 0. The bundled reporter explicitly returns a [failed status](https://playwright.dev/docs/api/class-reporter#reporter-on-end). Retests on all three versions exited 1 for an existing manifest and a nonexistent parent directory. The existing file stayed byte-for-byte unchanged.

The full run had **34 end events for 25 distinct IDs**. Six selected tests ran under two projects with two repeat indices. One [shared setup](https://playwright.dev/docs/test-projects#test-filtering) contributed one more ID and appeared on both shards. Four instances of a [serial pair](https://playwright.dev/docs/test-retries#serial-mode) each added two retry results. Static skip, fixme, runtime skip and the skipped serial follower all produced end events. The number of distinct IDs per shard was 13 and 13 on the older two versions and 15 and 11 on 1.66.1.

The union therefore catches missing outcomes but cannot prove that each shard ran its own setup, that every test ran exactly once, or that a skipped test body executed. Playwright documents [ID uniqueness within a session](https://playwright.dev/docs/api/class-testcase#test-case-id). Its [1.55.0 implementation](https://github.com/microsoft/playwright/blob/v1.55.0/packages/playwright/src/common/suiteUtils.ts#L81-L93) also encodes nonzero repeat indices. Generate the inventory afresh with the same checkout, version, config, selection flags and discovery environment as the shards. Avoid random or time-dependent test titles.

## Reproduce the comparison

In a scratch project with one of the above versions of `@playwright/test`, put these three files beside a copy of `inventory.cjs`.

```js
// playwright.config.js
module.exports = {
  fullyParallel: true, workers: 1, retries: 1,
  projects: [
    { name: 'setup', testMatch: /setup.spec.js/ },
    ...['east', 'west'].map(name => ({
      name, testMatch: /cases.spec.js/, dependencies: ['setup']
    }))
  ]
}
```

```js
// setup.spec.js
const { test } = require('@playwright/test')
test('seed', () => {})
```

```js
// cases.spec.js
const { test, expect } = require('@playwright/test')
test.describe('nested', () => {
  test.skip('keep skip', () => {})
  test.fixme('keep fixme', () => {})
  test('keep ok', () => {})
  test('keep runtime', () => test.skip())
  test.describe.serial('group', () => {
    test('keep flaky', ({}, info) => expect(info.retry).toBe(1))
    test('keep following', () => {})
  })
  test('drop', () => {})
})
```

Run from the scratch directory in a POSIX shell with a fresh reports directory. Adjust the checker path to your installation. Copy each ZIP before running the next shard because the reporter cleans its output directory.

```sh
mkdir reports
pw=node_modules/@playwright/test/cli.js
SHARDCHECK_INVENTORY=plan.json node "$pw" test --repeat-each=2 --grep keep --list --reporter=./inventory.cjs
for i in 1 2; do
  node "$pw" test --repeat-each=2 --grep keep --reporter=blob --shard="$i/2"
  cp blob-report/*.zip "reports/$i.zip"
done
python /path/to/shardcheck.py reports --total 2 --inventory plan.json --json
```

For the narrower selection use `--grep 'keep ok'`. For the failure cases throw an error in the seed test body, or add [`--max-failures=1 --retries=0`](https://playwright.dev/docs/test-cli) to discovery and both shard commands. Collect the ZIPs even on test failure. Use a fresh manifest path each time.
