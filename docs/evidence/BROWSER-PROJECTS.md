# Browser runs on two upstream projects

**A second run supplied the wrong shard and both reports still looked complete.** Combining the first shard from one run with the second shard from a separate invocation of the same suite produced all seven FAST titles and all nine Turbo titles. Playwright and rc.2 strict mode accepted both pairs. Pinning the original run ID rejected each pair. After this finding, rc.3 strict mode rejected both pairs on the same files even without an explicit run ID. The reruns used unchanged code, so this demonstrates a provenance gap. No test regression was planted.

## What ran on December 18, 2026

- [Microsoft FAST Todo tests](https://github.com/microsoft/fast/blob/1adf9d433862afdaf894dbdbd93fca1549e7defe/examples/test/tests/todo.pw.spec.ts) ran against the [client-rendered app](https://github.com/microsoft/fast/tree/1adf9d433862afdaf894dbdbd93fca1549e7defe/examples/csr/todo-app) with its [CSR adapter](https://github.com/microsoft/fast/blob/1adf9d433862afdaf894dbdbd93fca1549e7defe/examples/test/support/adapters/csr.ts). All seven tests passed, including add, toggle, delete, filter and footer counts. Only the csr-todo project ran. TypeScript 5.8.3 emitted ES2020 modules with experimental decorators and no type check. A local import map resolved FAST Element 3.1.4 package exports, a stylesheet link loaded the repository's design tokens, and the HTML entry pointed to compiled JS.
- [Hotwired Turbo autofocus tests](https://github.com/hotwired/turbo/blob/5fef20d57f1e09dc41c5083f5604fe7bb6a5dea6/src/tests/functional/autofocus_tests.js) ran against the [upstream fixtures](https://github.com/hotwired/turbo/blob/5fef20d57f1e09dc41c5083f5604fe7bb6a5dea6/src/tests/fixtures/autofocus.html) with the [8.0.23 UMD build](https://unpkg.com/@hotwired/turbo@8.0.23/dist/turbo.es2017-umd.js). Nine tests passed, including navigation into frames, inert elements and Turbo Stream focus behavior. The tenth case, page refresh with morphing, needs a POST endpoint unavailable on the static server and was excluded before execution.

Both test files ran unchanged. These were local subsets with a custom runner configuration, outside upstream CI. Windows, Edge 159.0.4402.55 headless, Node 24.24.0, Playwright Test 1.66.1 and Python 3.15.2. Each app ran on loopback with two workers, fully parallel scheduling, screenshots on and no retries. Each original ZIP contained one PNG per test. Shard 2 ran a second time for each app, adding seven successful executions to the 16 distinct cases.

## Observed results

Each numeric merge cell shows Playwright JSON `stats.expected` / distinct spec titles. Titles are unique within these two selections. Every numeric merge exited 0 with zero unexpected, flaky or skipped results. The last two columns show checker exit codes for both projects.

| Input in a fresh directory | FAST | Turbo | Strict in rc.2 | Strict with original run ID |
| --- | ---: | ---: | ---: | ---: |
| Both original ZIPs | 7 / 7 | 9 / 9 | 0 | 0 |
| Shard 2 omitted | 4 / 4 | 5 / 5 | 1 | 1 |
| Shard 1 copied over shard 2 | 8 / 4 | 10 / 5 | 1 | 1 |
| Shard 2 from the same project rerun | 7 / 7 | 9 / 9 | 0 | 1 |
| Shard 2 from the other project | exit 1 | exit 1 | 0 | 1 |

Playwright itself rejected the cross-project pair because the recorded test directories differed. The original strict mode accepted both mixed pairs. With rc.3, all four tagged mixes in the last two rows failed strict checking. Both original pairs still passed. The run ID check reported a mismatched or missing `metadata.shardcheckRun` and a missing slot. The duplicate case produced both `duplicate shard 1` and `missing shard 2`.

## Repeat the comparison

Use [Playwright sharding](https://playwright.dev/docs/test-sharding) with separate blob output paths for each invocation. Set `config.metadata.shardcheckRun` to one value shared by both original shards, then change it before repeating shard 2. Here the original values were `fast-1` and `turbo-1`, followed by `fast-2` and `turbo-2`. Copy the indicated ZIPs into each case directory as `1.zip` and `2.zip`. Run all three comparisons independently, even if the first check fails.

```sh
python src/shardcheck.py reports --total 2 --strict --json
python src/shardcheck.py reports --total 2 --strict --run-id fast-1 --json
playwright merge-reports --reporter=json reports
```

Use the matching ID for Turbo. Check before merging. Rechecking a previously merged directory produced a nested-directory warning because the merger extracted screenshot resources there. Use a fresh copy for each comparison.

### Original archive fingerprints

SHA-256 identifies the measured inputs. Fresh runs have different timestamps and hashes.

| ZIP | Bytes | SHA-256 |
| --- | ---: | --- |
| FAST 1 | 37944 | 5a56efbbf58c469c46195689cd4425207a69021b95daa54850c016731f41215c |
| FAST 2 | 31989 | 71f7224aad5f85e2cde80a96ab9e43a2ccde8af7fe2103f596dcb09a51ed96d0 |
| FAST rerun 2 | 31970 | 0e650930305cdb5aa0643d05014323dc94cf53efee1a99e4dc81aecdb679a2a2 |
| Turbo 1 | 66720 | 083371498dacdafd840ef1074b223deb0a08aef4941e7bcea4f66d20d6bb0d4c |
| Turbo 2 | 52378 | 77f21c0ff68907478f2c534a56606ab715fa6f5cf68871476853f8bf9db8c31d |
| Turbo rerun 2 | 52384 | c952fea32ecd664032bd2cc4d02f04771db540cb5b249d10c253d678f4270c1d |

## Follow-up with all ten Turbo autofocus cases

A separate Edge run included the previously excluded morphing case. A local Python handler reproduced the [upstream refresh route](https://github.com/hotwired/turbo/blob/5fef20d57f1e09dc41c5083f5604fe7bb6a5dea6/src/tests/server.mjs#L52-L55) for this fixture. It received the form POST at `/__turbo/refresh`, waited the requested 50 ms and issued a 302 redirect back to the autofocus page. The browser test observed the morph render and checked that focus stayed on the button. All ten tests in the unchanged file passed, five per shard, bringing the two projects to **17 distinct browser cases**.

**Copying shard 1 over shard 2 preserved the exact green count.** The clean and duplicate merges both reported 10 expected, zero unexpected, zero flaky and zero skipped. Only five distinct titles remained in the duplicate merge, down from ten. Omitting shard 2 yielded five expected and five distinct titles. Native merge exited 0 in all three cases. Strict mode accepted the clean pair and rejected both damaged sets, with identical outcomes when pinning `--run-id turbo-full`.

| Follow-up ZIP | Bytes | SHA-256 |
| --- | ---: | --- |
| Turbo full 1 | 66952 | c36ccebe65fbeaee6e27ebc6f7186db21abf1b7b89c5039d8368ba353e8e302e |
| Turbo full 2 | 69055 | 880f17fed50e02da53a8540ef4d217580dab3430d1bebf006f804efa61305e15 |
