# Named jobs and shared browser configurations

We verified [27 additional GitHub Actions artifacts](CI-ARTIFACTS-13.txt) from seven runs in four projects by comparing the outer ZIPs with published SHA-256 values. Across all four manifests this brings the archive to 135 artifacts from 29 runs in 17 repositories. The earlier [OpenObserve artifacts](CI-ARTIFACTS-12.txt) count once. We used upstream reports and workflow definitions locally on Windows and Ubuntu under WSL. No upstream workflow was modified or dispatched.

## What changed the design

| Workflow | Controlled change to a local copy | What detected it |
| --- | --- | --- |
| [OpenObserve](OPENOBSERVE-PLAN.md) | Swap two 26-file suites in the same directory. All 674 ID and outcome pairs remain. | Exact per-job file sets from the independent matrix. |
| [Cal.com community edition](CALCOM-NOTEBOOK.md) | Omit an entirely skipped job. The expected outcome count stays at 33. | Three named jobs from the selected workflow and pinned repository tree. |
| [Jupyter Notebook](CALCOM-NOTEBOOK.md) | Replace Firefox with Chromium. Both run the same 17 files. Half of the original 208 browser IDs disappear. | File lists alone are ambiguous. Project names resolve the jobs. |
| [DataHub](DATAHUB.md) | Substitute the first weighted partition for the second. Forty original IDs disappear. | Independent allocation based on the tier plan, weights and splitter. |
| [Element Web](ELEMENT-WEB.md) | Substitute Firefox for Chrome. The native HTML count remains 2,709 and 892 Chrome IDs disappear. | An inventory from an intact run caught this mutation. A deployed check needs an independent inventory. Only Ubuntu browser jobs and the Modules companion were included. |

These are examples of detectable faults. They do not establish how often those faults occur. The original reports were intact. A changed assignment can leave overall coverage unchanged.

## Local replay matrix

The packaged CLI and the composite Action's Bash step were each exercised on both systems. We checked exit codes, issue text, completion flags and issue counts. An invalid plan had to fail without setting outputs.

| Input group | Complete | Report issues | Invalid plan |
| --- | ---: | ---: | ---: |
| [Previous numbered cases](CI-TRIALS-12.md) | 31 | 43 | 0 |
| OpenObserve | 1 | 5 | 0 |
| Cal.com | 3 | 6 | 0 |
| Jupyter Notebook | 1 | 4 | 1 |
| DataHub | 2 | 3 | 0 |
| Element Web | 3 | 4 | 0 |
| Windows and Linux producer fixtures | 4 | 0 | 0 |
| **Total per OS and interface** | **45** | **65** | **1** |

The four additional fixtures were generated with Playwright 1.55.1 and 1.66.1 on each producer OS. Each contains two named reports from two projects, one all-skipped file and one path with a space. We replayed each fixture on both operating systems. The 111 cases comprise 107 workflow-based inputs including local mutations and an invalid plan, plus four fixtures. The count refers to local comparisons.
