# DataHub custom partitions on Ubuntu

Two GitHub Actions runs used Playwright 1.61.0 on Ubuntu with the same Chromium project and `../playwright.config.ts`. The [producer](https://github.com/datahub-project/datahub/blob/8d30dd9c4876c5de45e8168789f504fb41d2a074/.github/workflows/resusable-playwright-tests.yml#L247-L299) uses a weighted split and `--test-list`. Each blob is unsharded in Playwright metadata. The [second producer](https://github.com/datahub-project/datahub/blob/969c8706245ae788e9cd3261cd4f1095882be5a5/.github/workflows/resusable-playwright-tests.yml#L247-L299) uses the same naming convention. Explicit `report-1.zip` through `report-N.zip` names allow the [report job](https://github.com/datahub-project/datahub/blob/8d30dd9c4876c5de45e8168789f504fb41d2a074/.github/workflows/reusable-playwright-report.yml#L43-L93) to flatten the directory and produce HTML and JSON.

## Independent expected assignments

For each commit, we reconstructed the producer's assignments from the published [tier plan](https://github.com/datahub-project/datahub/blob/8d30dd9c4876c5de45e8168789f504fb41d2a074/.github/workflows/docker-unified.yml#L1870-L1882), [committed weights](https://github.com/datahub-project/datahub/blob/8d30dd9c4876c5de45e8168789f504fb41d2a074/e2e-test/ui/playwright/playwright_test_weights.json) and [splitter policy](https://github.com/datahub-project/datahub/blob/8d30dd9c4876c5de45e8168789f504fb41d2a074/.github/scripts/split_playwright_tests.py#L91-L119). No report observations fed the plan. We scaled each duration by the fraction of tests selected, falling back to the median known duration among selected files or one second if none had weights. We sorted by descending weight then path, placed each spec in the lightest bucket, and broke ties by lowest index. We recorded each bucket's sorted paths under its ZIP basename in a version 1 suite plan.

| Run | Files per ZIP | Distinct raw test IDs | Expected | Skipped | Flaky | Unexpected |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [A](https://github.com/datahub-project/datahub/actions/runs/50537437016) | 8, 10, 10 | 118 | 113 | 4 | 1 | 0 |
| [B](https://github.com/datahub-project/datahub/actions/runs/50537455349) | 7, 9, 10, 9 | 137 | 132 | 4 | 1 | 0 |

Seven blob artifacts, two tier plans and two HTML artifacts were retrieved through nightly.link and their outer SHA-256 digests checked against GitHub. We used Ubuntu under WSL, Node 24.24.0 and Playwright 1.61.0 for the local replay. The intact HTML totals and every test ID and outcome matched both hosted HTML reports. We ran no repository scripts or browser tests.

~~~sh
python playwright-shard-check.pyz named --suite-plan suites.json --github-run 50537437016 --expect-config ../playwright.config.ts
playwright merge-reports --reporter html ./named
PLAYWRIGHT_JSON_OUTPUT_NAME=merged-report.json playwright merge-reports --reporter json ./named
~~~

Use the corresponding run ID and plan in each directory. We ran native merges separately even after failed checks to measure their behavior.

| Local case | Distinct raw IDs | Native HTML total | Checker exit |
| --- | ---: | ---: | --- |
| A intact | 118 | 118 | 0 |
| B intact | 137 | 137 | 0 |
| A omit report-2.zip | 78 | 78 | 1, missing suite |
| A exchange contents of reports 1 and 2 | 118 | 118 | 1, both assignments differ |
| A copy report 1 over report 2 | 78 | 104 | 1, 10 missing and 8 unexpected files in report 2 |

All ten native merges exited 0. Exchanging two ZIPs preserved every ID and outcome. This demonstrates an assignment mismatch without lost coverage. Overwriting one ZIP lost 40 IDs despite keeping the same names and count.

For production, export the effective file lists after runner-specific filtering and exclude deliberately empty jobs. Other DataHub runs can remove scale tests after allocation. File assignments cannot prove that every selected test within a spec ran. These controls were local edits to intact inputs and do not imply errors in DataHub CI.
