# One shard used a different filter

All four Linux jobs passed. The merged JSON reported 56 expected tests and zero unexpected. The unsharded list contained 57. Only shard 1 used `--grep-invert EE-004`, excluding [one event emitter test](https://github.com/microsoft/playwright/blob/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/events/add-listeners.spec.ts#L27). No ZIP contents were edited for this run.

`--strict` accepted the four shard numbers. `--inventory` exited 1 and identified the missing test.

```text
missing test IDs (1): ['4fa77884206e95340be1-e2717d8f95feef43da14']
```

## Reproduce on Linux

I used Ubuntu 26.04.1 LTS under WSL, Linux Node 24.24.0, Playwright Test 1.66.1 and Python 3.14.4. The [upstream events suite](https://github.com/microsoft/playwright/tree/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/events) imports the core bundle via a [relative path](https://github.com/microsoft/playwright/blob/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/events/utils.ts#L23-L24). No browser was needed. These Bash commands recreate the local layout in an empty directory beside this repository using a fresh install in place of the installed packages I copied.

```bash
set -e
checker=$(realpath ../playwright-shard-check)
npm install --ignore-scripts --no-save @playwright/test@1.66.1
git clone --filter=blob:none --sparse https://github.com/microsoft/playwright.git pw
git -C pw sparse-checkout set tests/library/events
git -C pw checkout --detach cf55fb55de0fd7bfab5d663892a4676229857f9e
mkdir -p pw/packages events
cp -R node_modules/playwright-core pw/packages/
echo "module.exports={testDir:'./pw/tests/library/events',workers:1}" > events.config.js
cli=node_modules/@playwright/test/cli.js
node "$cli" test -c events.config.js --list --reporter="$checker/inventory.cjs" > events.json
for i in 1 2 3 4; do
  PLAYWRIGHT_BLOB_OUTPUT_FILE="$PWD/events/$i.zip" node "$cli" test \
    -c events.config.js --shard="$i/4" --reporter=list,blob
done
python3 "$checker/shardcheck.py" events --total 4 --inventory events.json
cp -R events filtered
PLAYWRIGHT_BLOB_OUTPUT_FILE="$PWD/filtered/1.zip" node "$cli" test \
  -c events.config.js --shard=1/4 --grep-invert EE-004 --reporter=list,blob
python3 "$checker/shardcheck.py" filtered --total 4 --strict
cp -R filtered merge-copy
node "$cli" merge-reports --reporter=json merge-copy > merged.json
# This final command should exit 1.
python3 "$checker/shardcheck.py" filtered --total 4 --inventory events.json
```

Use a copy for the native merge. In this run it extracted JSONL files and a `resources/` directory into its input directory. Strict mode rejects nested directories.

## Controls

The original shards passed 23, 7, 22 and 5 tests. The [reporter](../../src/inventory.cjs) produced byte-identical event inventories on Windows and Linux despite different absolute checkout paths. The Windows inventory also passed against the Linux ZIPs. This comparison covers one project configuration with a flat test directory. Regenerate the inventory for each intended selection. Applying the same mistaken filter to discovery and execution can hide an omission.

| Inputs | Native JSON expected / unexpected | Strict exit | Inventory exit |
| --- | ---: | ---: | ---: |
| Events, all four shards | 57 / 0 | 0 | 0 |
| Events, shard 1 filtered | 56 / 0 | 0 | 1 |
| Events, EE-004 removed locally | 56 / 0 | 0 | 1 |
| Unit subset, all three shards | 27 / 1 | 0 | 0 |
| Unit subset, AN-001 removed locally | 26 / 1 | 0 | 1 |

For the two local edits I removed the first test declaration and every event referencing its ID from a copy of shard 1. The shard numbers and remaining ZIPs were unchanged.

The second run used four [upstream unit specs](https://github.com/microsoft/playwright/tree/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/unit) with one worker and `fullyParallel: true`. I selected `android-webviews`, `helper`, `json-schema` and `sequence` by copying only those four spec files to the unit test directory. [NE-148](https://github.com/microsoft/playwright/blob/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/unit/helper.spec.ts#L20-L25) failed because the installed bundle exposed no `coreServer.helper` there. Its result still supplied a test ID. **Keep the producer exit status as a separate CI check.** All 28 IDs were present even though one test failed.
