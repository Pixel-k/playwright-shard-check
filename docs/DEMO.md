# Can 28 passes hide 14 missing tests?

[Save demo.html](demo.html) and open it in a browser. Switch between the intact run and the renamed copy. This offline walkthrough shows a recorded result. It reads no local reports.

## Reproduce it with Playwright

From a fresh source checkout with Python 3.10+ and Node.js installed, run the following commands. No browser download or GitHub account is needed.

~~~sh
npm install --no-save --ignore-scripts --no-audit @playwright/test@1.66.1
python scripts/demo_native.py
~~~

If you already have Playwright, skip the install and pass the path to your `node_modules/@playwright/test` directory as the script's argument. Use `python3` if needed.

The script runs 28 tests in two shards, copies the first report over the second in a separate directory and runs Playwright's own merger on both sets. We saw these results with Playwright 1.66.1 on Windows and Ubuntu.

| Input | ZIPs | Passes | Distinct test IDs | Merge exit | Shard check |
| --- | ---: | ---: | ---: | ---: | --- |
| Original reports | 2 | 28 | 28 | 0 | Pass |
| Renamed copy | 2 | 28 | 14 | 0 | Duplicate shard 1, missing shard 2 |

The file count and pass count stayed the same. Inside both ZIPs, the producer identified itself as shard 1. The default check can spot that mismatch without discovering any tests. It cannot spot a filter that silently excludes one test from an otherwise valid shard. For that, use an [independent inventory](INVENTORY.md).

## Try it without Node.js

Run `python src/shardcheck.py --demo` or `python playwright-shard-check.pyz --demo`. This version uses synthetic reports and also shows how strict mode handles a missing test ending. Both demos exit successfully when the expected problems are caught.

[Add the Action to a merge job](ACTION.md)
