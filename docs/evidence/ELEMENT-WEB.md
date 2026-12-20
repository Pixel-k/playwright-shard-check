# Element Web browser matrix on Ubuntu

In [this scheduled run](https://github.com/element-hq/element-web/actions/runs/50451888143), the [workflow](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L49-L50) chose one runner per browser instead of four. The three [browser jobs](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L123-L200) each recorded shard 1 of 1, the same GitHub run, `../../playwright.config.ts` and 892 distinct IDs. The separate [Modules job](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L203-L246) produced unsharded `report.zip` with 33 IDs.

We checked the outer SHA-256 digests of four nightly.link downloads against GitHub. The producers used Ubuntu 26.04 x64 for browsers and arm64 for Modules. We replayed just these Ubuntu inputs on Ubuntu under WSL with Node 24.24.0 and matching Playwright 1.66.0. The [upstream merge](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L337-L350) includes Desktop reports from other platforms. We excluded all Desktop inputs, so no equality claim applies to the hosted aggregate. We reproduced the [merge configuration](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/playwright-merge.config.ts#L10-L19) with `apps/web/playwright/e2e` as testDir and HTML auto-open disabled, omitting the custom reporters. No upstream code ran.

## Separate the browser groups before flattening

We checked Modules once alongside Chrome. Firefox and WebKit each had a separate directory. Each inventory here came from the completed IDs of the original intact browser blob. This is a fixed reference for mutation testing only. For independent coverage assurance, generate the expected inventory separately using the same browser and test selection.

~~~sh
python playwright-shard-check.pyz Chrome --total 1 --github-run 50451888143 --expect-config ../../playwright.config.ts --unsharded report.zip --inventory report-Chrome-1.zip.json
python playwright-shard-check.pyz Firefox --total 1 --github-run 50451888143 --expect-config ../../playwright.config.ts --inventory report-Firefox-1.zip.json
python playwright-shard-check.pyz WebKit --total 1 --github-run 50451888143 --expect-config ../../playwright.config.ts --inventory report-WebKit-1.zip.json
playwright merge-reports --config=playwright-merge.config.ts ./all-blob-reports
~~~

| Local case | Distinct raw IDs | Native HTML total | Checker |
| --- | ---: | ---: | --- |
| Intact Ubuntu inputs | 2,709 | 2,709 | All three groups pass |
| Firefox copied over Chrome under Chrome's name | 1,817 | 2,709 | Run and config pass, inventory rejects 892 missing IDs |
| Omit Chrome | 1,817 | 1,817 | Missing shard 1 |
| Omit Modules | 2,676 | 2,676 | Missing unsharded report |
| Add a second Chrome ZIP | 2,709 | 3,601 | Duplicate shard 1 |

Each native merge exited 0. The intact HTML showed 2,537 expected, 3 unexpected, 3 flaky and 166 skipped. A successful merge only describes report generation. The substitution retained the rendered count while losing every original Chrome ID. The faults were introduced locally and do not describe upstream errors.
