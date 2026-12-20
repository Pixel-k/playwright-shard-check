# Running two upstream Playwright suites

**Three passes can cover only two tests.** In the clock suite, replacing the second ZIP with a copy of the first left the native merge at three expected results and zero unexpected. The JSON showed two results under [set fixed time](https://github.com/microsoft/playwright-examples/blob/4eb82aedf58321da90332e5f7316b64d5914a6b1/tests/clock/clock.spec.ts#L3) and none for [manually advance time](https://github.com/microsoft/playwright-examples/blob/4eb82aedf58321da90332e5f7316b64d5914a6b1/tests/clock/clock.spec.ts#L9). Strict mode reported both duplicate shard 1 and missing shard 2.

## What ran

I ran unmodified tests from two Microsoft repositories on Windows with Node 24.24.0, Playwright Test 1.66.1 and Python 3.15.2. Local configs selected one suite per checkout. These measurements cover those suites only. I introduced the artifact errors locally after all seven producer commands passed.

- [Playwright event emitter tests](https://github.com/microsoft/playwright/tree/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/events) exercised the installed Playwright core bundle without launching a browser. Four file-based shards passed 23, 7, 22 and 5 tests.
- [Playwright Examples clock tests](https://github.com/microsoft/playwright-examples/blob/4eb82aedf58321da90332e5f7316b64d5914a6b1/tests/clock/clock.spec.ts) ran against the public demo in headless Microsoft Edge 159.0.4402.55. Fully parallel mode distributed the three tests in one file across three shards. Each passed one test.

## Results

Every native JSON merge exited 0 with zero unexpected, skipped or flaky tests. The two count columns show JSON `stats.expected` and the number of distinct `(file, line, title)` tuples across the merged specs. Those tuples uniquely identified the tests in both clean runs. They are specific to this experiment and can collide in parameterized or multi-project suites.

| Suite | ZIP contents by shard | Strict exit and issues | Expected | Distinct |
| --- | --- | --- | ---: | ---: |
| Events | 1, 2, 3, 4 | 0 | 57 | 57 |
| Events | 1, 3, 4 | 1 · missing 2 | 50 | 50 |
| Events | 1, 1, 3, 4 | 1 · duplicate 1, missing 2 | 73 | 50 |
| Clock | 1, 2, 3 | 0 | 3 | 3 |
| Clock | 1, 3 | 1 · missing 2 | 2 | 2 |
| Clock | 1, 1, 3 | 1 · duplicate 1, missing 2 | 3 | 2 |

With the uneven events shards, the duplicate added 23 results while removing seven. A minimum pass-count threshold of 57 would have accepted the resulting 73. The checker reads shard metadata and cannot establish which tests ran inside a given shard.

## Repeat the experiment

In an empty scratch directory beside a checkout named `playwright-shard-check`, use PowerShell with Git, Python, Node and Edge installed. The clock tests require network access to the demo. The events suite uses a relative [core bundle import](https://github.com/microsoft/playwright/blob/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/events/utils.ts#L23-L24), so place the published package at that location. The commands below use a fresh npm installation equivalent to the locally copied packages.

```powershell
npm install --ignore-scripts --no-save @playwright/test@1.66.1
git clone --filter=blob:none --sparse https://github.com/microsoft/playwright.git pw
git -C pw sparse-checkout set tests/library/events
git -C pw checkout --detach cf55fb55de0fd7bfab5d663892a4676229857f9e
git clone https://github.com/microsoft/playwright-examples.git examples
git -C examples checkout --detach 4eb82aedf58321da90332e5f7316b64d5914a6b1
New-Item -ItemType Directory pw/packages -Force | Out-Null
Copy-Item node_modules/playwright-core pw/packages -Recurse
"module.exports={testDir:'./pw/tests/library/events',workers:1}" | Set-Content events.config.js
"module.exports={testDir:'./examples/tests/clock',fullyParallel:true,workers:1,use:{channel:'msedge'}}" | Set-Content clock.config.js

$cli = 'node_modules/@playwright/test/cli.js'
foreach ($suite in 'events','clock') {
  $n = if ($suite -eq 'events') { 4 } else { 3 }
  foreach ($i in 1..$n) {
    $env:PLAYWRIGHT_BLOB_OUTPUT_FILE = "$PWD/$suite/raw/$i.zip"
    node $cli test -c "$suite.config.js" --reporter=list,blob "--shard=$i/$n"
    if ($LASTEXITCODE) { throw "Producer failed on $suite $i" }
  }
  Remove-Item Env:PLAYWRIGHT_BLOB_OUTPUT_FILE
  foreach ($case in 'good','missing','duplicate') {
    $dir = "$suite/$case"
    New-Item -ItemType Directory $dir -ErrorAction Stop | Out-Null
    $j = 0
    foreach ($i in 1..$n) {
      if ($case -eq 'missing' -and $i -eq 2) { continue }
      $source = if ($case -eq 'duplicate' -and $i -eq 2) { 1 } else { $i }
      $j++
      Copy-Item "$suite/raw/$source.zip" "$dir/$j.zip"
    }
    python ../playwright-shard-check/shardcheck.py $dir --total $n --strict --json
    Write-Output "Checker exit $LASTEXITCODE"
    node $cli merge-reports --reporter=json $dir > "$suite/$case.json"
    Write-Output "Merge exit $LASTEXITCODE"
    (Get-Content "$suite/$case.json" -Raw | ConvertFrom-Json).stats
  }
}
```

This diagnostic deliberately merges rejected inputs. In production, gate the merge on checker success. Keep each input directory fresh. After merging the clean events set, a second check on the same directory reported a nested `resources` directory created by the merger. Copying the original ZIPs to a fresh directory restored the clean result.
