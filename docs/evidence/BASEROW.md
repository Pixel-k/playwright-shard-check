# Baserow · A duplicate can increase the number of distinct HTML test IDs

We replayed [run 50513845240](https://github.com/baserow/baserow/actions/runs/50513845240) and [run 50506196503](https://github.com/baserow/baserow/actions/runs/50506196503). The first had 411 distinct test IDs in its original blobs. Replacing shard 3 with shard 2 removed 101 of those IDs. Yet the merged HTML contained **415 distinct IDs and three more expected results**. Checking distinct IDs after merge would miss this substitution.

## Method

The two runs used identical workflow files at the checkout commits recorded by the producers. The [matrix](https://github.com/baserow/baserow/blob/e89382ccd870d25310dd3ef2536d776fff3f2360/.github/workflows/ci.yml#L546-L565) selects four slots. [Chrome tests](https://github.com/baserow/baserow/blob/e89382ccd870d25310dd3ef2536d776fff3f2360/.github/workflows/ci.yml#L816-L827) exclude @slow. The [merge job](https://github.com/baserow/baserow/blob/e89382ccd870d25310dd3ef2536d776fff3f2360/.github/workflows/ci.yml#L846-L881) flattens the four artifacts into e2e-tests/blob-report. The [second workflow](https://github.com/baserow/baserow/blob/dad8d0501b8dfac21446b6ba4e66129b3fae5260/.github/workflows/ci.yml#L846-L881) has the same merge steps.

We retrieved eight shard artifacts and both published HTML reports via [nightly.link](https://nightly.link/). All ten SHA-256 digests matched the corresponding GitHub Actions pages. On Ubuntu under WSL with Node 24.24.0 and Playwright 1.64.1, we replayed the workflow command `npx playwright merge-reports --reporter html blob-report/` in an isolated e2e-tests directory for each case. We used a preinstalled matching CLI offline and preserved inner ZIP filenames. We did not run repository scripts, upstream tests or hosted jobs.

The two original local merges matched all six summary fields and every test ID and outcome pair in the corresponding upstream HTML. We read the embedded report.json without opening the HTML in a browser. Raw IDs below count distinct testId values on onTestEnd events before merging. HTML IDs count distinct testId values in the merged report. Every native merge exited zero. Every fault was introduced locally using copies of the first run.

| Inputs | Raw IDs | HTML IDs | HTML expected | Strict check |
| --- | ---: | ---: | ---: | --- |
| First original | 411 | 411 | 409 | Pass |
| Second original | 386 | 386 | 383 | Pass |
| Replace 3 with 2 | 310 | 415 | 412 | Duplicate 2 and missing 3 |
| Remove 2 | 306 | 306 | 305 | Missing 2 |
| Replace 2 with 1 | 306 | 409 | 408 | Duplicate 1 and missing 2 |
| Replace 2 with slot 2 of second run | 401 | 408 | 406 | Mixed GitHub runs |

## Where to integrate

After the download and before the native merge, run `python playwright-shard-check.pyz e2e-tests/blob-report --total 4 --strict` from the checkout root with the checker available there. Use the effective denominator from the Playwright command. This workflow has multiple job matrices and no adjacent shardTotal array. The `--workflow` shortcut correctly requests an explicit total. The second original contained a flaky result. Keep producer jobs required because structural completeness does not guarantee passing tests.
