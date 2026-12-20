# Playwright Shard Check

**28 passed. Only 14 distinct tests.** In our [Playwright 1.66.1 demo](docs/DEMO.md), a renamed copy of shard 1 replaced shard 2. The merge still succeeded. Playwright Shard Check reads the shard numbers inside the blob ZIPs and flags the duplicate and the gap before you publish.

![Two ZIPs and 28 passes in both runs. The intact run has 28 distinct test IDs. Replacing shard 2 with shard 1 leaves 14.](docs/demo.svg)

## Add it to GitHub Actions

If you already [merge Playwright blob reports](https://playwright.dev/docs/test-sharding), add this step **after download and before `merge-reports`**. The Action needs Bash and Python 3.10+. It reads local files without a token, extra reporter or package install.

Download one matrix into a fresh, flat folder with a distinct ZIP filename per shard. Set `total` to the **planned** number of shards, even if fewer reports arrived.

~~~yaml
- name: Check Playwright reports
  id: shards
  uses: Pixel-k/playwright-shard-check@28af783e8318589dda63f8b552194b715254e361 # v0.1.0-rc.17
  with:
    folder: all-blob-reports
    total: '4'
    warn-only: 'true'
~~~

**Start with a warning.** An incomplete set emits a warning and sets `steps.shards.outputs.complete` to `'false'`. The [example workflow](docs/examples/playwright.yml) labels diagnostic HTML as partial and skips empty merges. To block the merge, remove `warn-only`. Invalid inputs still fail. Keep the original test jobs required.

[Action inputs and outputs](docs/ACTION.md) · [Guides and troubleshooting](docs/README.md) · [Hosted Windows and Linux checks](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584504897)

## Try it locally

Download the [standalone CLI](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.17/playwright-shard-check.pyz), [verify it](docs/PRERELEASE.md#verify-the-downloads) and run the offline demo with Python 3.10+ (`python3` on some systems).

~~~sh
python playwright-shard-check.pyz --demo
~~~

Check your own files with `python playwright-shard-check.pyz reports --total 4`. From a source checkout, substitute `src/shardcheck.py` for the archive. Report checks use only the Python standard library. Optional [discovery](docs/INVENTORY.md#one-command-discovery) runs your installed Playwright in a trusted checkout.

[Interactive walkthrough and native demo](docs/DEMO.md) · [Prerelease downloads](https://github.com/Pixel-k/playwright-shard-check/releases/tag/v0.1.0-rc.17) · [Validation results](docs/VALIDATION.md) · [12 real workflow trials](docs/evidence/ADOPTION-17.md)

## What can slip through?

A numbered ZIP can come from the wrong run or contain the wrong tests. Add the check that matches your risk.

| Risk | Action input |
| --- | --- |
| Truncated event stream | `strict: 'true'` |
| Entire set from an old run | [`github-run`](docs/INTEGRATION.md#use-metadata-already-in-the-zip) |
| Same shard number from the wrong browser or matrix | [`expect-project`](docs/ACTION.md#dynamic-matrices-and-project-names) for distinct project names |
| One job silently excluded tests | [`inventory`](docs/INVENTORY.md#one-command-discovery) from `--discover plan.json` |
| Only some shards reran | [Stage the latest execution per slot](docs/RERUNS.md) before checking |
| Jobs split by browser, feature or file without `--shard` | [`suite-plan`](docs/NAMED-SUITES.md#generate-a-plan-from-discovery) with one plan per job |

Completeness and test success are separate. The checker cannot recover lost uploads, repair JSON exports or authenticate artifacts. [Reader limits](docs/FORMAT.md) · [Safe use](SECURITY.md)

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

Independent project. No affiliation with Microsoft or the Playwright team.
