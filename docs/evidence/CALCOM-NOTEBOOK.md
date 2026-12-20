# Named report trials with Cal.com and Jupyter Notebook

We downloaded 12 GitHub Actions artifacts via [nightly.link](https://nightly.link/) and checked the SHA-256 of every outer ZIP against its run page. Eleven contained an individual unsharded Playwright blob with one report.jsonl member. The other contained a published Jupyter Notebook HTML report. Every producer used Ubuntu. We replayed the merges on Windows with Node 24.24.0 and the matching Playwright CLI. No upstream application, repository script or downloaded HTML was executed.

These are local controls. We kept each original ZIP byte-for-byte intact. Faults changed only which ZIPs arrived, or which name each received. Each merge used a fresh directory. The rc.12 numbered checker rejected all intact sets for missing shard metadata. The new checks below use a plan derived independently from each pinned source tree.

## Cal.com community edition

[Run 43285494937](https://github.com/calcom/cal.diy/actions/runs/43285494937), [run 43082868940](https://github.com/calcom/cal.diy/actions/runs/43082868940) and [run 43074516449](https://github.com/calcom/cal.diy/actions/runs/43074516449) each supplied three unsharded reports. The [PR workflow](https://github.com/calcom/cal.diy/blob/99fe1b637059ae85a66409c8ce5c543b17cc9a80/.github/workflows/pr.yml#L380-L399) selects [App Store](https://github.com/calcom/cal.diy/blob/99fe1b637059ae85a66409c8ce5c543b17cc9a80/.github/workflows/e2e-app-store.yml#L99-L106), [Embed Core](https://github.com/calcom/cal.diy/blob/99fe1b637059ae85a66409c8ce5c543b17cc9a80/.github/workflows/e2e-embed.yml#L92-L99) and [Embed React](https://github.com/calcom/cal.diy/blob/99fe1b637059ae85a66409c8ce5c543b17cc9a80/.github/workflows/e2e-embed-react.yml#L84-L93) conditionally. These three jobs were present in the sampled runs. Other runs can select a different plan.

For each recorded checkout we applied [the three project directories and filename patterns](https://github.com/calcom/cal.diy/blob/99fe1b637059ae85a66409c8ce5c543b17cc9a80/playwright.config.ts#L129-L159) to the full Git tree. The [second checkout's config](https://github.com/calcom/cal.diy/blob/ef7954d16ab50882ca2f263c551537115b8a8bb1/playwright.config.ts#L129-L159) matched. This yielded one file for App Store, six for Embed Core and one for Embed React. We used the names report--calcom-app-store.zip, report--calcom-embed-core.zip and report--calcom-embed-react.zip. The producer commit recorded by Playwright can differ from the PR head.

The [report workflow](https://github.com/calcom/cal.diy/blob/99fe1b637059ae85a66409c8ce5c543b17cc9a80/.github/workflows/e2e-report.yml#L189-L199) passes the original run to [a downstream merge job](https://github.com/calcom/cal.diy/blob/99fe1b637059ae85a66409c8ce5c543b17cc9a80/.github/workflows/merge-reports.yml#L29-L39). We replayed its flattened layout and ran Playwright 1.57.0 with `merge-reports --reporter html ./all-blob-reports`. A separate JSON merge on fresh copies supplied statistics. All 18 merges exited zero. We had no upstream merged reference for these runs. We compared local controls with the first intact run.

| Inputs | Expected / skipped | Distinct completed IDs in input | Named check with producer run pinned |
| --- | ---: | ---: | --- |
| Each of three original sets | 33 / 8 | 41 | Pass |
| Omit App Store | 33 / 5 | 38 | Missing suite |
| Replace App Store with Embed React | 35 / 6 | 38 | Wrong files under App Store |
| Exchange the App Store and Embed React ZIPs | 33 / 8 | 41 | Wrong files under both names |
| Take App Store from another run | 33 / 8 | 41 | Run mismatch |
| Add a second App Store ZIP under another name | 33 / 11 | 41 | Unexpected suite |
| Use the entire second run instead | 33 / 8 | 41 | Run mismatch |

Omitting App Store left the expected count unchanged because all three of its tests were skipped. The exchange preserved every merged ID and outcome. It violated the declared name-to-file mapping without losing a test. The run check matters because all three runs had the same IDs and outcomes. Use the producing run ID passed to the downstream job.

## Jupyter Notebook

[Run 50479415967](https://github.com/jupyter/notebook/actions/runs/50479415967) produced report-chromium.zip and report-firefox.zip. Its [matrix and producer commands](https://github.com/jupyter/notebook/blob/5f479d894eb5390db7cc8e9c64193b50a107114a/.github/workflows/ui-tests.yml#L30-L81) set filenames and tags for each browser. The [shared Playwright config](https://github.com/jupyter/notebook/blob/5f479d894eb5390db7cc8e9c64193b50a107114a/ui-tests/playwright.config.ts#L1-L15) uses the supplied blob filename. The [pinned test tree](https://github.com/jupyter/notebook/tree/5f479d894eb5390db7cc8e9c64193b50a107114a/ui-tests/test) independently yielded 17 spec files for each browser. Both suites use exactly the same file paths. A files-only mapping is ambiguous.

The [merge job](https://github.com/jupyter/notebook/blob/5f479d894eb5390db7cc8e9c64193b50a107114a/.github/workflows/ui-tests.yml#L100-L145) reads [Playwright 1.65.1 from the lockfile](https://github.com/jupyter/notebook/blob/5f479d894eb5390db7cc8e9c64193b50a107114a/ui-tests/yarn.lock#L3117), flattens both uploads and runs `merge-reports --reporter html,github ./blob-reports/`. We replayed those arguments and read the JSON embedded in each HTML file without opening it in a browser. All five native merges exited zero. The intact replay matched all six upstream HTML statistics and all 208 ID and outcome pairs.

| Inputs | Distinct completed IDs in input | Distinct merged HTML IDs | Missing original ID and outcome pairs |
| --- | ---: | ---: | ---: |
| Original | 208 | 208 | 0 |
| Omit Firefox | 104 | 104 | 104 |
| Replace Firefox with Chromium | 104 | 208 | 104 |
| Exchange both names | 208 | 208 | 0 |
| Add a second Chromium ZIP | 208 | 312 | 0 |

Replacing Firefox with Chromium preserved every summary field, including all 208 expected results, yet removed 104 original IDs. Pinning the GitHub run or config cannot distinguish these reports. Require the project name for each ZIP alongside its expected files. A project or file check alone cannot prove every test inside a file was collected.


The rc.13 CLI rejected the files-only plan as ambiguous with exit 2. With expected project lists of ["chromium"] and ["firefox"] for the corresponding ZIPs, the original passed. The missing report, duplicate, exchange and extra report each failed with exit 1. For the duplicate and exchange controls the diagnostic identified mismatched projects.

We used these commands on the intact sets, substituting each original producer ID for Cal.com. For the controlled Cal.com faults we requested run 43285494937 throughout.

~~~sh
python playwright-shard-check.pyz all-blob-reports --suite-plan plan.json --github-run 43285494937 --expect-config playwright.config.ts
python playwright-shard-check.pyz blob-reports --suite-plan notebook-projects.json --github-run 50479415967 --expect-config playwright.config.ts
~~~
