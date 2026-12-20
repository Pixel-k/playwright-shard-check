# Check a Playwright merge job

Add one step between downloading the Playwright blob ZIPs and running `merge-reports`. The checker reads local files without extracting them or calling the GitHub API. It requires Bash and Python 3.10+ (`python` or `python3`). The hosted Action needs no checkout of its own.

## Add the check to an existing workflow

Use a fresh, flat folder of ZIPs from one test matrix. Set `total` from the planned matrix. Counting the files that arrived would hide missing uploads. This example [pins the Action to a full commit SHA](https://docs.github.com/en/actions/reference/security/secure-use).

~~~yaml
- name: Check Playwright reports
  id: shards
  uses: Pixel-k/playwright-shard-check@6cc00e9bb5bd69bf00b53c69e872d46da033933f # v0.1.0-rc.16
  with:
    folder: all-blob-reports
    total: '4'
    warn-only: 'true'
~~~

Here is what to expect with that step and the [complete example workflow](examples/playwright.yml). [See the four hosted trials](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50581664872). The HTML label describes the report set. A complete set can contain failed tests.

| Reports received | `complete` | `issue-count` | HTML if the merge succeeds |
| --- | --- | --- | --- |
| Shards 1, 2, 3, 4 | `true` | 0 | Complete |
| Shards 1, 3, 4 | `false` | 1 | Partial |
| Shards 1, 1, 3, 4 | `false` | 2 | Partial |
| Empty directory | `false` | 4 | Merge skipped |

Try the third case on a disposable copy. Replace shard 2 with a copy of shard 1 under the original second filename. Look for **Missing shard 2. Duplicate shard 1.** in the job summary. [Hosted Windows and Linux example](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50581461724).

## Start from the complete workflow

Copy [playwright.yml](examples/playwright.yml) to `.github/workflows/` in an npm project with a lockfile and Playwright installed locally.

1. Adapt the test command. If you use custom reporters, [add blob to your reporter array](INTEGRATION.md#preserve-existing-reports) and omit `--reporter=blob`.
2. Set `shardIndex`, `shardTotal` and the checker's `total` together. Give each shard both a unique artifact name and a unique [ZIP filename](https://playwright.dev/docs/test-reporters#blob-reporter) before [flattening downloads](https://github.com/actions/download-artifact#download-multiple-filtered-artifacts-to-the-same-directory).
3. Rerun all jobs together. The example selects the current attempt only. Partial reruns and [setup jobs](INTEGRATION.md#setup-and-other-unsharded-reports) need an explicit selection policy.

If only failed jobs upload artifacts, a complete set is usually impossible. Check the [producer policy](INTEGRATION.md#producer-checklist) before enabling a gate. For multiple matrices, [validate each group separately](INTEGRATION.md#several-numbered-groups-in-one-merge).

Keep the producer jobs required. Warning mode leaves the merge available for diagnostics. A malformed ZIP can still fail Playwright's native merge. The example uploads HTML only after a successful merge.

## Block publication

Remove `warn-only` to fail the step on any issue. Later steps [require success by default](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions#status-check-functions). To keep diagnostic HTML while publishing only complete results from successful producers, leave warning mode on and use this condition on a separate publication step in the example's merge job.

~~~yaml
if: needs.tests.result == 'success' && steps.shards.outputs.complete == 'true' && steps.merge_html.outcome == 'success'
~~~

Use your own producer job ID in place of `tests` and your merge step ID in place of `merge_html`. If you only need the check result in the same job, use `steps.shards.outputs.complete == 'true'`.

## When the check cannot run

If the step fails without a `complete` value, check that the download directory exists, that you supplied exactly one of `total` and `suite-plan` and that the runner can read every plan file. An empty directory is a valid input and reports missing shards. A missing directory is an input error, including in warning mode.

The summary also shows inventory counts and missing suite counts. One diagnostic can represent several missing IDs. Detailed logs may include names and example IDs. [Keep reports and raw logs private](../SECURITY.md).

## Inputs

| Input | Meaning |
| --- | --- |
| `folder` | Required fresh, flat directory. Use lowercase `.zip` and distinct filenames. |
| `total` | Planned numbered shards from 1 to 1,024. Supply this or `suite-plan`. |
| `suite-plan` | [Unsharded jobs](NAMED-SUITES.md) with expected files and optional projects and IDs. |
| `strict` | Validate event order and attempts. Defaults to `false`. |
| `unsharded` | [Required setup ZIPs](INTEGRATION.md#setup-and-other-unsharded-reports), one basename per line, alongside numbered shards. |
| `inventory` | [Independent test ID file](INVENTORY.md) for a numbered family. |
| `unique-tests` | With inventory, reject IDs repeated across numbered shards. Defaults to `false`. |
| `github-run` | Require the [producing GitHub run](INTEGRATION.md#use-metadata-already-in-the-zip) on every report. |
| `expect-config` | Match recorded config path on numbered or named reports, excluding setup companions. |
| `run-id` | Require an exact `metadata.shardcheckRun` value set by producers. |
| `warn-only` | Report issues without failing the step. Defaults to `false`. |

Named plans, inventories, required companions and identity checks enable strict mode. Strict mode alone cannot detect an entirely stale set. Use a GitHub run pin when the producers include it. A run ID alone cannot distinguish attempts.

## Outputs

| Output | Meaning |
| --- | --- |
| `complete` | String `'true'` if selected checks passed, `'false'` if report issues were found, including in warning mode. |
| `issue-count` | Count of diagnostics. A faulty report can cause multiple issues. |

Invalid input or an unavailable directory always fails and may leave outputs unset. Never infer completeness from an empty output. [Troubleshooting](INTEGRATION.md#partial-reports) · [Reader limits](FORMAT.md)

## Install a local copy instead

Download the [Action bundle](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.16/playwright-shard-check-action-0.1.0-rc.16.zip) and [verify the checksums](PRERELEASE.md#verify-the-downloads). From the root of your project, extract it into a fresh location.

~~~sh
python -m zipfile -e playwright-shard-check-action-0.1.0-rc.16.zip .github/actions
~~~

Commit `.github/actions/playwright-shard-check/` including its license and `src` files. Check out the repository before running the step and replace its `uses` value with `./.github/actions/playwright-shard-check`. The bundle contains only the Action. Download the [CLI](CLI.md) separately for local checks and inventory discovery.
