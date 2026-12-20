# OpenObserve uses named suites without numbered Playwright shards

**Update for rc.13** — The [full attempt walkthrough](OPENOBSERVE-PLAN.md) validates all 19 uploads using `--suite-plan`. The original numbered-mode experiment follows.

[Run 50554137826](https://github.com/openobserve/openobserve/actions/runs/50554137826) makes a useful negative control. We verified 19 Linux producer artifacts and one merged report. Every blob omitted Playwright shard metadata. Replacing one suite with a copy of another preserved all six aggregate statistics and the number of distinct ID and outcome pairs in the merged JSON. The replacement still removed three of the original pairs.

## Existing safeguards

The [matrix job](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L169-L202) reads a [named suite plan](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/tests/ui-testing/ci-matrix/ci_matrix_regression.json). All 19 testfolder names in this checkout had matching uploads for attempt 1. The [producer](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L321-L391) runs selected file paths, can narrow reruns to previous failures and names artifacts by test folder and attempt.

The [merge job](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L397-L502) describes a prior runner-specific silent merge problem. It uses a different runner and selects the current attempt's artifacts. Download failures are tolerated. If the directory is empty or unavailable, the job queries Actions for producer conclusions. It emits an empty report when some jobs succeeded and none failed, or errors otherwise. For nonempty input it requests HTML and JSON and requires both output files to exist. Those checks address missing output. They do not reconcile every received ZIP with the suite plan. This replay did not reproduce or diagnose the earlier runner issue.

## Negative trial

We verified the 20 SHA-256 digests listed by GitHub after downloading via [nightly.link](https://nightly.link/). All producer reports identified Ubuntu 24.04, Playwright 1.55.1, the same run URL and the same config path. Each inner ZIP contained only report.jsonl. We replayed the [native command and output settings](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L484-L501) with Windows Node 24.24.0 and the matching installed CLI. We kept the original filenames and a fresh folder per case. Both expected files existed and all native merges exited zero. Only local copies were altered.

| Input | Expected / skipped | Distinct raw test IDs | Distinct merged ID and outcome pairs | Missing original pairs |
| --- | ---: | ---: | ---: | ---: |
| Original | 643 / 31 | 674 | 674 | 0 |
| Omit OnlineEvals, all skipped | 643 / 12 | 655 | 655 | 19 |
| Put DataSources in place of Reports | 643 / 31 | 671 | 674 | 3 |

The original local JSON matched all published summary fields and the complete multiset of spec IDs and test statuses. The substitution preserved even start time and duration, yet three original pairs disappeared. The native merger assigned distinct IDs to the repeated cases.

## Why the numbered checker does not fit

The rc.11 CLI correctly reported missing shard metadata on all 19 original blobs with `--total 19 --strict`. It rejected `--total 0` even with all 19 names provided. The `--unsharded` option covers companions to a numbered family. It cannot identify the 19 named suites here.

A suitable integration would preserve the outer artifact identity and compare it to the independently generated list of jobs expected for that attempt, with explicit handling for skipped jobs and filtered retries. Counts and filenames alone cannot detect the content substitution. Detecting it requires per-suite evidence, such as an independently discovered test inventory or producer-bound suite metadata. All suites recorded the same config, so a config pin would not distinguish them. Keep this case separate from successful numbered workflow validations.
