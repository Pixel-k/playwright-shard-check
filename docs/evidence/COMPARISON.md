# Four planned tests, five passes

One shard ran a broader selection than its partner. The boundary between the two slices moved, so both ran case3. All four planned IDs appeared, and Playwright merged five passes. Adding `--unique-tests` to the inventory check identified case3 on slots 1 and 2.

## Side-by-side results

Windows, Node 24.24.0, Playwright Test 1.63.0. Two real shard processes per scenario ran a controlled browser-free suite. All rows used unedited ZIPs and fresh receipts. Each tool evaluated its own inputs.

| Scenario | [Native JSON merge](https://playwright.dev/docs/test-sharding) | [Shard Audit](https://github.com/4onv/playwright-shard-audit/tree/2626a638f9d019c7f659d8a208c8a2a4caab7564) | [Run Audit](https://github.com/mytestapp20261001-collab/playwright-run-audit/tree/9b9f4032cfd2dc1414ec67f63e941a21e6e06807) | Inventory | Inventory + unique |
| --- | --- | --- | --- | --- | --- |
| Matching selections | 4 passes | Pass | Complete | Pass | Pass |
| Shard 2 excludes case3 | 3 passes | Missing 3 | Complete | Missing 3 | Missing 3 |
| Shard 1 excludes case1 | 4 passes | Missing 1, repeated 3 | Complete | Missing 1 | Missing 1, repeated 3 |
| Shard 1 includes case5 in selection | 5 passes | Repeated 3 | Complete | Pass | Repeated 3 |
| One planned case, empty second shard | 1 pass | Pass | Complete | Pass | Pass |

Numbers in the audit columns identify cases. The checker prints opaque IDs. Use [local lookup](../INVENTORY.md) to map an ID to a title. These tests measure behavior under specific inputs, not real-world incident rates.

## Choosing a tool

- Shard Audit gives titles and assignment details before execution. It needs a baseline and per-shard discovery receipts. Use it to diagnose collection. A discovery receipt cannot establish that an assigned test finished.
- Run Audit checks per-shard discovery and outcomes with a planned attempt and environment. Each run here completed its local selection, so its verdict was correct for that scope. We used 1.63.0 because the pinned reporter supports 1.62.0 and 1.63.0.
- This checker uses the actual downloaded ZIPs. No producer change is needed for slot or strict checks. For an independent comparison, add one unsharded discovery run. Repeated setup can be intentional, so unique ownership is optional. The tool cannot determine intended allocation to a particular shard.
- Playwright's merger generates the report. Keep that step and the producer exit statuses. An [upstream request about empty shards](https://github.com/microsoft/playwright/issues/43128) illustrates why teams differ on empty slots. Our one-test control would flag a false alarm under a blanket ban.

## Reproduce the selections

Create a single sample.spec.js with the following contents. Use fullyParallel enabled, one worker, the blob reporter and the pinned Run Audit reporter with its two-slot example plan. Set each reporter's output to a separate fresh path. For each row, run Shard Audit with its unsharded and two sharded list commands. Run inventory.cjs on the same unsharded selection. Then run the two producers with the same flags as their respective discovery commands. Save each ZIP immediately and check a clean copy before merging.

~~~js
const { test } = require('@playwright/test')
for (let i = 1; i <= 4; i++) test('case' + i, async () => {})
~~~

Use no filters for the first row. In rows two and three use `--grep-invert case3` only on shard 2 or `--grep-invert case1` only on shard 1 respectively. For row four increase the loop bound to five and exclude case5 with `--grep-invert case5` everywhere except shard 1. Its slice is cases 1–3, while shard 2 gets 3–4. For the last row return to four cases and use `--grep case1` everywhere.

## Two separate corruption controls

In copies of the matching run, deleting one test's status made native merge exit zero with one unexpected result. Removing the entire project event instead made native merge exit one. Both passed the previous inventory check. Strict mode now rejects both before merge. These were edits to copies of ZIPs, separate from the real filter changes above.
