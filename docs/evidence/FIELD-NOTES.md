# What happens when the failing shard disappears?

Checked 18 December 2026. In three local Playwright versions, removing one ZIP erased the only unexpected result. The native merger still exited successfully. That makes a pre-merge check useful for teams publishing a supposedly complete report. Keep the original test jobs required for deciding whether tests passed.

## Evidence from teams

- [Nava issue 1133](https://github.com/navapbc/template-infra/issues/1133) describes a precise failure mechanism. Upload ran only after successful tests, while merge ran after failures too. The [proposed fix](https://github.com/navapbc/template-infra/pull/1134) changes the upload condition. Fix that upstream first. A checker cannot recover the missing traces.
- [NuRNYC PR 14](https://github.com/NuRNYC/playwright-typescript-automation-framework/pull/14) reports exit zero for missing, duplicated and failed results on 1.64.1. The merged change verifies separate artifact directories and ZIP contents and requires job outcomes independently. Teams with an equivalent guard may have little reason to switch.
- [FastAPI template PR 149](https://github.com/eddiethedean/async-full-stack-fastapi-template/pull/149) deliberately preserves partial diagnostics after failures. If adopting that approach, retain the failed completeness check and label any partial report clearly. Skip the merge when no reports exist.
- [Workflows issue 87](https://github.com/narduk-enterprises/workflows/issues/87) describes how retrying only failed jobs leaves successful producers on earlier attempts. For a single-attempt policy, rerun the entire matrix. For selective retries, define how to select each slot and carry provenance across attempts before using a shared run ID.

These public reports and implementations establish specific use cases. They cannot establish prevalence, conversion or willingness to pay.

## Existing options

See the [direct comparison](COMPARISON.md) for local runs against both Playwright audit tools and the native merger.

GitHub repository API snapshot on 18 December 2026. The project links pin the inspected README. The counts link to live metadata, which can change. Dates are last repository pushes in UTC.

| Option | What it checks | Stars / forks | Pushed |
| --- | --- | --- | --- |
| [Artifact Doctor](https://github.com/vxxqv/gh-artifact-doctor/blob/596a91f9678f907a753ad40bba808c32c8eeed53/README.md) | GitHub artifact inventory by name, including [numbered shards](https://github.com/vxxqv/gh-artifact-doctor/pull/1) | [4 / 0](https://api.github.com/repos/vxxqv/gh-artifact-doctor) | Dec 8 |
| [shardcheck](https://github.com/jum-apzn/shardcheck/blob/85865229a45535746bcba128ee0331ad797ccb21/README.md) | Sidecar records, file hashes and highest observed attempt per slot | [0 / 0](https://api.github.com/repos/jum-apzn/shardcheck) | Oct 9 |
| [Playwright Shard Audit](https://github.com/4onv/playwright-shard-audit/blob/2626a638f9d019c7f659d8a208c8a2a4caab7564/README.md) | Unsharded inventory versus test assignments reported by each shard | [0 / 0](https://api.github.com/repos/4onv/playwright-shard-audit) | Nov 21 |
| [playwright-run-audit](https://github.com/mytestapp20261001-collab/playwright-run-audit/blob/9b9f4032cfd2dc1414ec67f63e941a21e6e06807/README.md) | Planned shards, discovered tests and terminal results | [1 / 0](https://api.github.com/repos/mytestapp20261001-collab/playwright-run-audit) | Oct 5 |

The narrow advantage here is checking embedded slot numbers in existing [Playwright blob reports](https://playwright.dev/docs/test-sharding#merging-reports-from-multiple-shards) without adding a reporter or sidecar. A renamed copy still carries its original number. Use the optional inventory when a correctly numbered shard might have run the wrong tests. Avoid advertising this as just “shardcheck” given the name collision. The small public counts provide little evidence of adoption. This was a targeted [repository search](https://github.com/search?q=%22missing+shards%22+%22playwright%22+in%3Areadme&type=repositories), not a census.

## Reproduce the local experiment

[compatibility.py](../../scripts/compatibility.py) runs browser-free JavaScript tests in temporary directories. Run from this directory with Node, Python and npm available. Each npm prefix below should be a fresh scratch directory. To use an existing installation, pass its @playwright/test directory directly.

~~~sh
npm install --prefix probe-144 --ignore-scripts @playwright/test@1.44.1
npm install --prefix probe-155 --ignore-scripts @playwright/test@1.55.0
npm install --prefix probe-166 --ignore-scripts @playwright/test@1.66.1
python scripts/compatibility.py probe-144/node_modules/@playwright/test probe-155/node_modules/@playwright/test probe-166/node_modules/@playwright/test
~~~

Local execution used Windows, Node 24.24.0, Python 3.15.2 and matching npm registry archives of @playwright/test, playwright and playwright-core unpacked directly, since npm was unavailable. The probe ran with three installed package paths as above. Each runner used one worker, fully parallel test selection, one retry, three shards and explicit permission for an empty shard. The config supplied metadata.shardcheckRun equal to probe.

| Playwright | Blob version | onConfigure.config.shard | Complete set, default / strict | Removed shard 2, default / strict | Native merge exits, before / after |
| --- | --- | --- | --- | --- | --- |
| 1.44.1 | 2 | absent | 0 / 0 | 1 / 1 | 0 / 0 |
| 1.55.0 | 2 | absent | 0 / 0 | 1 / 1 | 0 / 0 |
| 1.66.1 | 2 | present | 0 / 0 | 1 / 1 | 0 / 0 |

Selected output common to all three versions, omitting native timing fields and formatting the stats as JSON.

~~~text
complete [] 0 {"expected": 3, "issues": []}
complete ['--strict'] 0 {"expected": 3, "issues": []}
complete ['--run-id', 'probe'] 0 {"expected": 3, "issues": []}
merge 0 {"expected": 0, "skipped": 0, "unexpected": 1, "flaky": 1}
missing failure [] 1 {"expected": 3, "issues": ["missing shard 2"]}
missing failure ['--strict'] 1 {"expected": 3, "issues": ["missing shard 2"]}
missing failure ['--run-id', 'probe'] 1 {"expected": 3, "issues": ["missing shard 2"]}
merge 0 {"expected": 0, "skipped": 0, "unexpected": 0, "flaky": 1}
~~~

The checker’s expected value counts slots. The merger’s expected value counts test outcomes. Shard 1 emitted two test endings and passed on retry. Shard 2 emitted two and failed. Shard 3 emitted zero and passed. With the wrong run ID, both sets exited 1 and identified every remaining ZIP as mismatched.

Two practical findings from the initial probe changed the implementation and test setup.

1. Requiring a second shard field in configuration rejected every intact 1.44.1 and 1.55.0 report. Strict mode now compares the field when present. All versions had embedded header numbers and the same blob version, so checking the version alone would miss this difference.
2. Native merge created a resources directory in the input folder. A second preflight there correctly objected to a nested directory. Use fresh downloads before each check. The probe gives each native merge its own copy.

This exercise covered nine generated reports and six native merges per full probe. It did not run a hosted CI job, download real user artifacts or establish support for every intermediate version.
