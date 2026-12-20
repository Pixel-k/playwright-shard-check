# What changes when an existing project adopts the checker?

The rc.9 trials used three public GitHub projects. The packaged CLI checked all 12 report sets on both Windows and Ubuntu under WSL. The table records where the producers ran. We selected suites and changed runner settings locally. None of these trials establishes adoption by upstream maintainers.

| Project | Producer | Result and recommendation |
| --- | --- | --- |
| [Playwright Testing Library](TESTING-LIBRARY.md) | Windows, headless Edge | Both jobs passed with 21 of 22 tests after a one-shard filter change. Keep discovery independent and match the project's Playwright version. |
| [Playwright CTRF reporter](CTRF.md) | Linux, Node | Six selections covered 20 cases, including skips, retries and timeouts. A filtered rerun lost one of four similarly named cases. Add blob to the existing reporter array to preserve CTRF. |
| [Test Automation University course example](https://github.com/raptatinha/tau-introduction-to-playwright/blob/c5a150d9f0e0ae85327c573cfd6d6029d0f9a7f0/tests-examples/demo-todo-app.spec.ts) | Windows, headless Edge | All 24 results arrived despite two intentional failures. Stopping a producer early left two IDs without outcomes. Keep failed producer jobs visible even when a report is complete. |

The strict check accepted all 12 sets. Inventory with unique ownership flagged the two filter changes and one early stop. The other nine sets matched their plans, including a [72-case browser launch failure](TESTING-LIBRARY.md). A complete report can describe a broken test environment.

## Why the course suite matters

The upstream spec deliberately uses a [wrong expected title](https://github.com/raptatinha/tau-introduction-to-playwright/blob/c5a150d9f0e0ae85327c573cfd6d6029d0f9a7f0/tests-examples/demo-todo-app.spec.ts#L23-L25) and a [locator matching multiple elements](https://github.com/raptatinha/tau-introduction-to-playwright/blob/c5a150d9f0e0ae85327c573cfd6d6029d0f9a7f0/tests-examples/demo-todo-app.spec.ts#L200-L203). Running without early stopping yielded 22 passes and two failures. Inventory passed. With shard 1 stopped after two failures and the same shard 2 ZIP, native merge reported 20 passes, two failures and two skips. Inventory identified two planned IDs with no completed attempts. The UI's skipped count can include cases that never started. An explicit skipped outcome does count toward completeness.

To reproduce, check out the linked revision. We used Windows, Node 24.24.0, Playwright Test 1.66.0 and dotenv 18.0.10. We kept the original spec, Playwright configuration and environment helper. A local probe.config.ts selected installed Edge.

~~~ts
import config from './playwright.config'
export default { ...config, use: { ...config.use, channel: 'msedge' } }
~~~

Set CI=1 and use the following base command. The example visits a live TodoMVC demo and can change with the site.

~~~sh
npx --no-install playwright test -c probe.config.ts --project=ci tests-examples/demo-todo-app.spec.ts
~~~

1. Append `--list --reporter=./inventory.cjs` with SHARDCHECK_INVENTORY set to a fresh plan path. Unset it after listing.
2. Run with `--shard=1/2 --reporter=blob --retries=0` and then slot 2. We deliberately replaced the HTML reporter for this isolated probe. Preserve each ZIP immediately, including the failed first job.
3. In a second directory pair the same slot 2 with a run using `--shard=1/2 --reporter=blob --max-failures=2`, keeping the upstream two retries. Both the retry limit and early-stop setting differ in this control. Both failed cases exhausted retries and Playwright explicitly reported two unstarted tests.
4. Compare each directory with `--total 2 --inventory plan.json --unique-tests` and merge separate copies with Playwright's JSON reporter.

## Suggested rollout

Start in warning mode on one suite. Save the producer outcomes and existing report formats. Check a known-good inventory before making the job required. Enable unique ownership only when setup and teardown do not intentionally repeat across shards. Keep publication of incomplete reports separate from the test job verdict.
