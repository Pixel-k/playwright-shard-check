# Windows inventory checks

**Two selections of nine Turbo tests differed by one case.** The Edge run skipped the page refresh with morphing. Independent discovery instead excluded the first autofocus on load. Both selections contained nine tests. The checker reported one missing ID and one unexpected ID, then exited 1. This comparison used two unedited ZIPs from a fresh run with five passes on shard 1 and four on shard 2.

## Four original report sets

On December 18, 2026, I reused the original Windows ZIPs from [FAST and Turbo](BROWSER-PROJECTS.md) and [Playwright events and clock](PROJECT-TESTS.md). I ran fresh, unsharded discovery in each checkout using the matching configuration, Playwright Test 1.66.1, Node 24.24.0 and [inventory.cjs](../../src/inventory.cjs). I independently compared the listed IDs with the IDs on completed test events. All 77 matched across 11 ZIPs. Python 3.15.2 ran the [checker](../../src/shardcheck.py).

For each suite, I copied the reports and selected the first `onTestBegin` ID in shard 1. I removed its project declaration, any suites left empty, all events mentioning that ID and any resources no longer referenced. I retained shard metadata and the passing end record. This simulates a lost test after execution. The original reports remained unchanged.

| Suite | ZIPs | Native expected, original → edited | Inventory exit, original → edited | Missing ID in edited copy |
| --- | ---: | ---: | ---: | --- |
| FAST Todo CSR | 2 | 7 → 6 | 0 → 1 | 6a070e41e412014bfad3-1267e7a484ca60751317 |
| Turbo autofocus, full file | 2 | 10 → 9 | 0 → 1 | d538e90dcd333da2a380-08f6348770e83f81a83c |
| Playwright events | 4 | 57 → 56 | 0 → 1 | 4fa77884206e95340be1-e2717d8f95feef43da14 |
| Playwright Examples clock | 3 | 3 → 2 | 0 → 1 | 218eb078ae9d79f54cb4-f2629e14ef234a5290cf |

Playwright's JSON merger exited 0 for all eight sets with zero unexpected, skipped or flaky results. Strict checking alone accepted every edited copy, including the clock shard with zero remaining tests. Adding the inventory identified exactly the removed ID each time.

## Reproduce the equal-count comparison

Use the [Turbo autofocus fixture setup](BROWSER-PROJECTS.md) with the Playwright project named `turbo`, fully parallel scheduling, two workers and the full file selected. Place the checker and reporter in the current directory. Use a fresh reports directory. The following PowerShell example applies each exclusion on the command line with a common configuration.

~~~powershell
$omitRefresh = 'page refreshes with morphing'
$omitLoad = 'autofocus first autofocus element on load'
foreach ($i in 1,2) {
  $env:PLAYWRIGHT_BLOB_OUTPUT_FILE = "$PWD/reports/$i.zip"
  npx playwright test --grep-invert $omitRefresh --reporter=blob "--shard=$i/2"
  if ($LASTEXITCODE) { throw "Shard $i failed" }
}
Remove-Item Env:PLAYWRIGHT_BLOB_OUTPUT_FILE
foreach ($pattern in $omitRefresh,$omitLoad) {
  $env:SHARDCHECK_INVENTORY = "$PWD/$pattern.json"
  npx playwright test --list --grep-invert $pattern --reporter=./inventory.cjs
  if ($LASTEXITCODE) { throw "Discovery failed" }
  python src/shardcheck.py reports --total 2 --inventory "$env:SHARDCHECK_INVENTORY"
}
Remove-Item Env:SHARDCHECK_INVENTORY
~~~

The matching selection exited 0. The alternate selection exited 1. Comparing the nine-test run with full discovery flagged only the missing refresh test. Comparing the full run with the nine-test inventory flagged only the extra refresh test.

**Keep the project name consistent.** The older nine-test ZIPs came from an unnamed project. Listing the same nine titles with an unnamed project passed against those ZIPs. Comparing that list with the fresh named project reported nine missing and nine unexpected IDs. Check project names and selection filters before diagnosing lost artifacts. Discovery with a shard filter or with zero matches exited 1 and wrote no inventory to stdout.
