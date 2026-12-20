# OpenMetadata merge queue and independent test IDs

Two Ubuntu merge-group runs uploaded unsharded Playwright 1.65.1 reports with explicit names, plus a separate archive of plans and the merged HTML. We downloaded [run A](https://github.com/open-metadata/OpenMetadata/actions/runs/50509544552) and [run B](https://github.com/open-metadata/OpenMetadata/actions/runs/50512838697) artifacts through [nightly.link](https://nightly.link/) and verified all 22 outer SHA-256 digests against GitHub. Both originals were intact. The faults below were introduced locally.

## Source of expectations

The [planning job](https://github.com/open-metadata/OpenMetadata/blob/db3a6465828bd4eaf311ad6ae8de65bbd8f998c5/.github/workflows/reusable-playwright-e2e.yml#L896-L915) writes a separate `playwright-shard-plans` artifact. We used the individual job plans, excluding the matrix index. Each `shardId` maps to `report-<shardId>.zip`. Strip `playwright/e2e/` from each planned file. Use the project list and planned `testIds` as the baseline for that ZIP.

There is one important adjustment. The [Data Insight configuration](https://github.com/open-metadata/OpenMetadata/blob/db3a6465828bd4eaf311ad6ae8de65bbd8f998c5/openmetadata-ui/src/main/resources/ui/playwright.config.ts#L405-L420) adds [setup dependencies](https://github.com/open-metadata/OpenMetadata/blob/db3a6465828bd4eaf311ad6ae8de65bbd8f998c5/openmetadata-ui/src/main/resources/ui/playwright.config.ts#L291-L304) and teardown. These four tests are outside the scheduler's test list. We used their project names, filenames and literal test titles from both pinned revisions in a minimal declaration-only fixture. Running Playwright 1.65.1 `test --list` with `inventory.cjs` produced four IDs independently of any results. We added those IDs, files and projects to each plan containing Data Insight. For production, export the full effective selection with dependencies directly at discovery time.

We compared the independent plans with actual inputs. Run A had six ZIPs and 321 assignments. [Run B's configuration](https://github.com/open-metadata/OpenMetadata/blob/d2a99da604418056539fec762104eddd077a7cb0/openmetadata-ui/src/main/resources/ui/playwright.config.ts#L405-L420) yielded twelve ZIPs with 1,545 assignments and 1,541 distinct raw IDs. Four dependency IDs belonged in two ZIPs each. A global rule forbidding repeated IDs would have flagged a valid run.

## Native merges and checker results

On Windows, Node 24.24.0 and Playwright 1.65.1 replayed the [HTML merge](https://github.com/open-metadata/OpenMetadata/blob/d2a99da604418056539fec762104eddd077a7cb0/.github/workflows/playwright-postgresql-e2e.yml#L429-L442) in fresh directories. Each native merge exited 0. Both intact outputs matched all six published summary values and every rendered test ID and outcome pair. The checker pinned each original run ID and `../../playwright.config.ts`.

| Local inputs | HTML total | File and project check | With expected test IDs |
| --- | ---: | --- | --- |
| A intact | 321 | Pass | Pass |
| A omit one test | 320 | Pass | One missing |
| B intact | 1,545 | Pass | Pass |
| B omit one test | 1,544 | Pass | One missing |
| B exchange assignments | 1,545 | Pass | Both assignments wrong |

For each omission we removed one Advanced Search test declaration and its events from a 91-test file. For the exchange we moved six tests from Chromium 01 to 03 and one back, including declarations and matching events. All seven came from the same `Features/AIMode/CustomPropertiesPanel.spec.ts` file. Every published summary value and rendered ID and outcome pair survived the swap. Per-ZIP expectations identified six missing and one unexpected ID in one job, and the inverse in the other.

## Where this check fits

OpenMetadata already [verifies producer coverage](https://github.com/open-metadata/OpenMetadata/blob/db3a6465828bd4eaf311ad6ae8de65bbd8f998c5/.github/workflows/reusable-playwright-e2e.yml#L1966-L1983). A separate check after [artifact download](https://github.com/open-metadata/OpenMetadata/blob/db3a6465828bd4eaf311ad6ae8de65bbd8f998c5/.github/workflows/playwright-postgresql-e2e.yml#L319-L345) would check which results actually reached HTML generation. The existing summary job skips downloading the plan on merge-group events. An integration would need to make the expected assignments available there. No upstream workflow was changed.
