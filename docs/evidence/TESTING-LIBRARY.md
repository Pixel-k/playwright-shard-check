# Windows browser trial with Playwright Testing Library

The [upstream element-handle suite](https://github.com/testing-library/playwright-testing-library/blob/6ee1a07aecbfebfa0c250184b2ee925d0229944f/test/fixture/element-handles.test.ts) passed 22 tests in headless Edge. Giving only shard 2 an extra exclusion silently removed [the last deferred-page test](https://github.com/testing-library/playwright-testing-library/blob/6ee1a07aecbfebfa0c250184b2ee925d0229944f/test/fixture/element-handles.test.ts#L208). Neither ZIP was edited. Every producer exited 0.

| Input | Shard passes | Native JSON merge | Strict | Inventory plus unique |
| --- | --- | --- | --- | --- |
| Same selection | 11 and 11 | Exit 0, 22 expected | 0 | 0 |
| Extra filter on shard 2 | 11 and 10 | Exit 0, 21 expected | 0 | 1, one missing ID |

Both native merges had zero skipped, unexpected and flaky outcomes. The checker identified `911a7c0dec4ed35e350f-b3a9c39f5862e1962b4d`. These are local compatibility findings. The upstream project did not install or endorse the checker.

## Reproduction

Windows, Node 24.24.0, Playwright Test 1.66.1, Edge 159.0.4402.55 and Python 3.12.16. Verified all 46 upstream files byte-for-byte against revision `6ee1a07aecbfebfa0c250184b2ee925d0229944f`. In a scratch parent install @playwright/test 1.66.1 plus @testing-library/dom 7.31.2, wait-for-expect 3.0.2, rollup 2.61.1, @rollup/plugin-commonjs 21.0.1, @rollup/plugin-node-resolve 13.3.0 and @rollup/plugin-replace 4.0.0. The latter six versions come from the upstream lockfile. Avoid installing the project's original devDependencies in the child checkout for this probe.

From the checkout, build the local fixture bundle with `node ../node_modules/rollup/dist/bin/rollup -c`. Add a local `probe.config.ts` alongside the original config.

~~~ts
import upstream from './playwright.config'
export default {
  ...upstream, reporter: 'blob', workers: 2, fullyParallel: true,
  use: {...upstream.use, channel: 'msedge'}
}
~~~

Use `node ../node_modules/@playwright/test/cli.js test -c probe.config.ts element-handles` as the base command. First append `--list --reporter=./inventory.cjs` with the bundled reporter available and SHARDCHECK_INVENTORY set to a fresh plan. Then append `--shard=1/2` and `--shard=2/2` in separate invocations. Save each generated ZIP before the next invocation. For the negative control, repeat only shard 2 with `--grep-invert 'deferred page.*findByAll'`. Check each pair in its own flat folder with `--total 2 --inventory plan.json --unique-tests`. Merge copies using Playwright's JSON reporter.

## Adoption limits

Full discovery on 1.66.1 failed due to a fixture cycle involving the upstream screen fixture and Playwright's context and page. The element-handle suite is the upstream project's existing legacy fixture selection. Playwright 1.44.1 independently listed all 72 fixture tests but could not launch this Edge build on either shard. Both jobs exited 1 with 36 failures each. All 72 IDs had terminal outcomes, so both strict and inventory-plus-unique checks returned 0. Keep producer status required even if coverage matches.
