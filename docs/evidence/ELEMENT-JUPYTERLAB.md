# Element Call and JupyterLab · Different projects can share a config

We replayed **40 original Playwright ZIPs from three GitHub Actions runs** under Ubuntu on WSL with Node 24.24.0. We fetched 14 public artifacts via [nightly.link](https://nightly.link/) and verified their SHA-256 digests against GitHub's artifact metadata. Eleven artifacts held the original ZIPs, including JupyterLab's 30-file aggregate. Three contained independent HTML reports. All original local merges matched their published HTML summary statistics and every sorted test ID and outcome pair.

The producers used Ubuntu 24.04. We used the installed Playwright CLI matching each report in place of the workflow package launcher. We kept the native merge arguments and filenames, disabled browser auto-open and read the embedded report JSON directly. We did not run the upstream applications, test jobs, downloaded repository scripts or hosted artifact service. All changes below were made to local copies. Every native merge exited zero. This demonstrates what can escape a merge check, without implying that these projects have seen those failures.

In the tables, raw IDs count distinct test IDs on completed attempts across the original blob streams. HTML IDs count distinct test IDs in the native merged report. The merger can generate new IDs for repeated entries. The checker columns use rc.11 strict mode with the intended GitHub run and recorded config pinned. For the inventory controls we took the complete original numbered family's reported IDs as a fixed reference. This tests substitutions and cannot establish independent discovery coverage.

## Element Call

[Run 50436294263](https://github.com/element-hq/element-call/actions/runs/50436294263) and [run 50435313496](https://github.com/element-hq/element-call/actions/runs/50435313496) used [identical](https://github.com/element-hq/element-call/blob/c516cd54d3dadd1edeacb911d863d49b8f8f7383/.github/workflows/test.yaml#L79-L102) [matrix definitions](https://github.com/element-hq/element-call/blob/9db6b432ce3ac7f89c32a9f950b8a7e14dbecddf/.github/workflows/test.yaml#L79-L102). Chromium and Widget each have two slots. Firefox and Mobile share a single unsharded report. The [merge job](https://github.com/element-hq/element-call/blob/9db6b432ce3ac7f89c32a9f950b8a7e14dbecddf/.github/workflows/test.yaml#L156-L197) flattens all five inputs and checks producer status separately. We ran Playwright 1.65.1 with `merge-reports --reporter html ./all-blob-reports`.

| Inputs | Raw IDs | HTML IDs | Expected / flaky / skipped | Slot and identity checks |
| --- | ---: | ---: | ---: | --- |
| First run | 204 | 206 | 136 / 4 / 66 | Pass |
| Second run | 204 | 206 | 136 / 5 / 65 | Pass |
| Remove Chromium 2 | 163 | 165 | 97 / 3 / 65 | Missing 2 |
| Replace Chromium 2 with Chromium 1 | 163 | 206 | 138 / 3 / 65 | Duplicate 1 and missing 2 |
| Replace Chromium 2 with the other run's Chromium 2 | 204 | 206 | 135 / 5 / 66 | Wrong run |
| Replace Chromium 2 with Widget 2 | 163 | 175 | 106 / 4 / 65 | Pass, inventory catches 41 missing IDs |
| Omit Firefox and Mobile | 101 | 102 | 97 / 4 / 1 | Missing required unsharded ZIP |

For a check before staging, separate Chromium and Widget into two flat directories. Run `--total 2` on each. Require `--unsharded report-firefox-mobile.zip` alongside one family when that job is planned. The reports share `../playwright.config.ts`. The numbered Chromium inventory held 82 IDs. Each Widget slot included the same `build-embedded` setup ID, giving 19 distinct IDs from 20 declarations across two reports. The Widget inventory passed and `--unique-tests` correctly flagged the shared dependency. Omit the uniqueness option when that overlap is intentional.

## JupyterLab

[Run 50557184892](https://github.com/jupyterlab/jupyterlab/actions/runs/50557184892) used a [dynamic plan](https://github.com/jupyterlab/jupyterlab/blob/9007ee13c20c619ab009623f00d576ced10a6f8f/scripts/ci_ui_matrix.py#L25-L65). The [download and reconciliation step](https://github.com/jupyterlab/jupyterlab/blob/9007ee13c20c619ab009623f00d576ced10a6f8f/.github/workflows/galata.yml#L510-L558) overlays new ZIPs onto an aggregate, citing [actions/download-artifact issue 298](https://github.com/actions/download-artifact/issues/298). It checks for at least one ZIP. The [cleanup step](https://github.com/jupyterlab/jupyterlab/blob/9007ee13c20c619ab009623f00d576ced10a6f8f/.github/workflows/galata.yml#L632-L641) aggregates and removes individual shards. We flattened the published aggregate and used Playwright 1.65.0 with `merge-reports --config merge.config.js --reporter html,json,github ./artifacts/final/`, the workflow's `testDir` of `.` and JSON output filename. We could not reconstruct the history of individual uploads.

| Inputs | Raw IDs | HTML IDs | Expected / skipped | Slot and identity checks |
| --- | ---: | ---: | ---: | --- |
| All 30 original ZIPs | 1,756 | 1,766 | 1,760 / 6 | Pass |
| Remove JupyterLab 2 | 1,622 | 1,632 | 1,626 / 6 | Missing 2 |
| Replace JupyterLab 2 with JupyterLab 1 | 1,622 | 1,766 | 1,759 / 7 | Duplicate 1 and missing 2 |
| Replace JupyterLab 2 with JupyterLab Firefox 2 | 1,622 | 1,766 | 1,760 / 6 | Pass, inventory catches 134 missing IDs |

The cross-browser substitution preserved **all six JSON statistics**, including start time and duration. The published HTML ID and outcome pairs exposed the discrepancy. Each six-shard browser family had 804 original IDs and shared the recorded `playwright.config.js` and run ID. For this case compare against an independent inventory per browser, or use a distinct producer key per family.

Check the effective plan after reconciliation. This run had six numbered families, JupyterLab and JupyterLab Firefox with six slots each, Documentation, Galata and Memory Leak with two each, and CSP with one. We required the eleven additional example ZIPs by exact name alongside CSP. The plan can vary between runs. Keep that list independent of what was downloaded.
