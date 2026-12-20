# Three named jobs with shared authentication

[Agentic Playwright Suite run 50522150567](https://github.com/ella79/agentic-playwright-suite/actions/runs/50522150567) produced Ubuntu Playwright 1.66.1 blobs from [Chromium and WebKit](https://github.com/ella79/agentic-playwright-suite/blob/32445dec6fcde62248d4868d0006bbdafe01704b/.github/workflows/ci.yml#L211-L268) and [visual regression](https://github.com/ella79/agentic-playwright-suite/blob/32445dec6fcde62248d4868d0006bbdafe01704b/.github/workflows/ci.yml#L293-L342). We checked the SHA-256 of all three outer artifacts from [nightly.link](https://nightly.link/) against GitHub. The [merge job](https://github.com/ella79/agentic-playwright-suite/blob/32445dec6fcde62248d4868d0006bbdafe01704b/.github/workflows/ci.yml#L661-L675) flattens the reports and renders HTML.

## Independent test discovery

We read the [pinned project definitions](https://github.com/ella79/agentic-playwright-suite/blob/32445dec6fcde62248d4868d0006bbdafe01704b/playwright.config.ts#L118-L185) and literal suite and test titles in 19 tracked files. We built declaration-only fixtures preserving those titles, relative file paths, projects and setup dependencies. No upstream application, test implementation or config code ran. For each of the three projects, we ran Playwright 1.66.1 `test --list --project PROJECT --reporter=./inventory.cjs` on the corresponding fixtures and used the discovered IDs as that ZIP's expected list.

| Inner ZIP | Planned files | Test assignments |
| --- | ---: | ---: |
| report-e2e-chromium.zip | 10 | 23 |
| report-e2e-webkit.zip | 10 | 23 |
| report-visual-regression.zip | 10 | 34 |

All 80 assignments matched the original reports. One shared authentication test belongs in all three ZIPs. The outer artifact `blob-report-vr` contains `report-visual-regression.zip`. Mapping a job to its inner ZIP by blindly replacing a prefix would fail here.

## Local controls

On Windows with Node 24.24.0, we used Playwright 1.66.1 `merge-reports --reporter html ./all-blob-reports` in separate fresh directories. All native merges exited 0. The reference was our local intact merge. We pinned the GitHub run, `playwright.config.ts` and exact file and project sets in every check.

| Input | HTML expected | File and project check | With test IDs |
| --- | ---: | --- | --- |
| Three originals | 80 | Pass | Pass |
| Omit one of two Chromium cart tests | 79 | Pass | One missing |
| Replace one Chromium ID throughout the stream | 80 | Pass | One missing, one unexpected |

The omission removed the declaration and all events for one test. The synthetic ID substitution changed one hexadecimal digit in its declaration and all matching events. All six HTML summary fields stayed equal. The simulated faults occurred only in local copies.

When publishing a past run, use [the workflow's selected source run](https://github.com/ella79/agentic-playwright-suite/blob/32445dec6fcde62248d4868d0006bbdafe01704b/.github/workflows/ci.yml#L495-L506) for the run pin and retrieve the corresponding discovery plan. A fresh publishing job may have a different run ID.
