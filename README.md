# Playwright Shard Check

**28 passed. Only 14 distinct tests.** A renamed copy of shard 1 can take the place of shard 2. Playwright still merges both ZIPs. This check reads the shard numbers inside the reports and flags the duplicate and the gap before you publish.

![Two ZIPs and 28 passes in both runs. The intact run has 28 distinct test IDs. Replacing shard 2 with shard 1 leaves 14.](docs/demo.svg)

## Add it to GitHub Actions

If you already [merge Playwright blob reports](https://playwright.dev/docs/test-sharding), add this step after download and before `merge-reports`. The basic check needs no new reporter, token or package install.

1. Unzip the [Action bundle](docs/ACTION.md) into `.github/actions/` and commit it. Check out your repository in the merge job. The step below uses that local copy.
2. Use a fresh, flat folder of ZIPs from one test matrix. Set `total` to the planned number of shards, even if fewer reports arrived.

~~~yaml
- name: Check Playwright reports
  id: shards
  uses: ./.github/actions/playwright-shard-check
  with:
    folder: all-blob-reports
    total: '4'
    warn-only: 'true'
~~~

**Start with a warning.** Keep your merge step so you can inspect failures. An incomplete set emits a warning, lists affected shards in the job summary and sets `steps.shards.outputs.complete` to `'false'`. To block the merge, remove `warn-only`. Invalid inputs always fail. Keep the original test jobs required.

[Full workflow and outputs](docs/ACTION.md) · [Setup jobs, retries and mixed roots](docs/INTEGRATION.md)

## Try it locally

From this checkout, run the offline demo with Python 3.10+ (`python3` on some systems).

~~~sh
python src/shardcheck.py --demo
~~~

To check your own files, run `python src/shardcheck.py reports --total 4`. The [standalone CLI](docs/CLI.md) uses only the Python standard library. The Action also needs Bash.

[Try the interactive walkthrough or reproduce the merge](docs/DEMO.md) · [View the workflow evidence](docs/evidence/CI-TRIALS-14.md)

## What can slip through?

A numbered ZIP can come from the wrong run or contain the wrong tests. Add the check that matches your risk.

| Risk | Action input |
| --- | --- |
| Truncated event stream | `strict: 'true'` |
| Entire set from an old run | [`github-run`](docs/INTEGRATION.md#use-metadata-already-in-the-zip) |
| One job silently excluded tests | [`inventory`](docs/INVENTORY.md) from independent discovery |
| Jobs split by browser, feature or file without `--shard` | [`suite-plan`](docs/NAMED-SUITES.md) with optional IDs per ZIP |

Completeness and test success are separate. The checker cannot recover lost uploads, repair JSON exports or authenticate artifacts. [Reader limits](docs/FORMAT.md) · [Safe use](SECURITY.md)

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

Independent project. No affiliation with Microsoft or the Playwright team.
