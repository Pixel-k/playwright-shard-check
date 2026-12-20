# Published partial merge and numbered workflow controls

We checked 21 GitHub Actions artifact ZIPs from six runs across three repositories against their published SHA-256 digests. We downloaded through nightly.link, read the blob metadata and inspected the pinned workflow files. All producers ran on Ubuntu. Replays ran on Ubuntu under WSL with Node 24.24.0 and the Playwright version recorded in each blob. We used fresh directories and compared the HTML report data without executing the HTML or upstream source. All six original sets reproduced all six hosted statistics and every distinct test ID and outcome pair. Eleven additional cases changed only local file selections.

## Nextcloud Photos

**A real missing upload.** [Run 50560070177](https://github.com/nextcloud/photos/actions/runs/50560070177) shows an out-of-memory annotation for [shard 1 of 2](https://github.com/nextcloud/photos/actions/runs/50560070177/job/156008987376). [Shard 2](https://github.com/nextcloud/photos/actions/runs/50560070177/job/156008987283) and [report merging](https://github.com/nextcloud/photos/actions/runs/50560070177/job/156016553060) succeeded. The [summary](https://github.com/nextcloud/photos/actions/runs/50560070177/job/156016553095) failed, correctly preserving the workflow failure. The available uploads included only shard 2 and the HTML report. Merging that single blob reproduced all 93 published results, with 91 expected, one flaky and one skipped. The checker reported **missing shard 1** on the original input.

The [matrix](https://github.com/nextcloud/photos/blob/2cfb0e7fa876f411e2cd817c2ff31a52c40c9281/.github/workflows/playwright.yml#L85-L91) specifies two slots. The [merge job](https://github.com/nextcloud/photos/blob/2cfb0e7fa876f411e2cd817c2ff31a52c40c9281/.github/workflows/playwright.yml#L140-L216) runs even when a producer fails. We used the same HTML and GitHub reporters and a local merge config matching the test root in [the pinned config](https://github.com/nextcloud/photos/blob/2cfb0e7fa876f411e2cd817c2ff31a52c40c9281/tests/playwright/merge.config.ts). To keep diagnostic reports available, run the Action in warning mode before merging and identify incomplete reports in the summary. Preserve the existing producer status check.

Two further runs used identical workflow text. [Run 50564447603](https://github.com/nextcloud/photos/actions/runs/50564447603) and the partial run used Playwright 1.65.1. [Run 50564225704](https://github.com/nextcloud/photos/actions/runs/50564225704) used 1.62.1.

| Run | Original HTML total | Remove slot 2 | Copy slot 1 over slot 2 |
| --- | ---: | ---: | ---: |
| 50564447603 | 186 | 93 | 186, losing 93 original ID and outcome pairs |
| 50564225704 | 177 | 89 | 178, losing 88 original pairs |

Both original complete sets passed. The checker rejected both omissions and substitutions. Combining slot 1 from 50564447603 with slot 2 from 50560070177 produced 186 results. The checker flagged mixed runs. The two complete runs are controls at separate revisions. They do not establish the number of tests missing from the partial run.

## Carbon Design System

The [AVT workflow](https://github.com/carbon-design-system/carbon/blob/302f0cca4466b8a7403f3c4e0111d2f3413ed7a1/.github/workflows/ci.yml#L300-L420) filters Chromium tests with a tag, assigns four numbered shards and merges their HTML with the selected Playwright version. [Run 50486817408](https://github.com/carbon-design-system/carbon/actions/runs/50486817408) and [run 50486853599](https://github.com/carbon-design-system/carbon/actions/runs/50486853599) used Playwright 1.66.0. Both complete sets passed their own run and config checks.

| Input for 50486817408 | Total | Expected | Flaky | Skipped | Diagnostic |
| --- | ---: | ---: | ---: | ---: | --- |
| Original | 425 | 376 | 2 | 47 | None |
| Omit slot 2 | 327 | 288 | 1 | 38 | Missing slot |
| Slot 1 over slot 2 | 436 | 388 | 2 | 46 | Duplicate and missing slots |
| Slot 2 from 50486853599 | 425 | 377 | 1 | 47 | Mixed runs |
| All four from 50486853599 | 425 | 378 | 0 | 47 | GitHub run mismatch |

The two published reports contained the same 425 test IDs. In the last control two flaky outcomes became expected. An ID inventory alone could not distinguish the runs. Pin the intended run on every ZIP.

## Playwright QA Showcase

[Run 50480047094](https://github.com/tayguara/playwright-qa-showcase/actions/runs/50480047094) used Playwright 1.64.1. The [matrix and report job](https://github.com/tayguara/playwright-qa-showcase/blob/01aef7d0187782000382bec20d1cbb20844ffced/.github/workflows/playwright.yml#L106-L170) split three projects across two shards and emitted HTML and JSON. We checked that both files existed. The intact run passed. Removing slot 2 produced 14 expected outcomes. Copying slot 1 over slot 2 preserved all six HTML statistics and 28 expected results, while losing 14 original ID and outcome pairs. The checker caught both changes.

## Reproduction

All 17 native merges exited zero. The checker returned 0 for five complete inputs and 1 for the original partial set and eleven local controls. Both the explicit count and the adjacent-array workflow shortcut gave the same results for every input. Use the pinned workflow from the intended revision and a clean flat folder of inner blob ZIPs.

~~~sh
python playwright-shard-check.pyz photos --workflow .github/workflows/playwright.yml --github-run 50560070177 --expect-config ../../../playwright.config.ts
python playwright-shard-check.pyz carbon --total 4 --github-run 50486817408 --expect-config ../playwright.config.js
python playwright-shard-check.pyz showcase --total 2 --github-run 50480047094 --expect-config playwright.config.ts
~~~

These are local replays of public inputs. Only the Photos partial case reflects an observed incomplete upstream merge. None of these projects was running this checker in the sampled workflows.
