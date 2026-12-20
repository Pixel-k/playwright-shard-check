# Check a Playwright merge job

Already collecting Playwright blob ZIPs? Install the Action and add one step after downloading the reports. It reads local ZIPs without extracting them and uses no GitHub API calls.

## Use the hosted Action

Use `Pixel-k/playwright-shard-check@v0.1.0-rc.15` in a merge job with Bash and Python 3.10+. The [prerelease notes](https://github.com/Pixel-k/playwright-shard-check/releases/tag/v0.1.0-rc.15) include the full commit SHA for pinning. GitHub downloads the Action automatically. No checkout is needed for the checker itself.

## Install a local copy instead

Download `playwright-shard-check-action-0.1.0-rc.15.zip` and verify it against [the release checksums](PRERELEASE.md). From the root of your Playwright project, extract it into a fresh location.

~~~sh
python -m zipfile -e playwright-shard-check-action-0.1.0-rc.15.zip .github/actions
~~~

Commit `.github/actions/playwright-shard-check/` with its license and `src` files. The merge job needs a checkout, Bash and Python 3.10+. The Action tries `python` and then `python3`. The small bundle is for the Action only. Use the separate CLI for local checks and inventory discovery.

For a local install, replace the `uses` value in the examples below with `./.github/actions/playwright-shard-check`.

## Keep diagnostics available

~~~yaml
- name: Check Playwright reports
  id: shards
  uses: Pixel-k/playwright-shard-check@v0.1.0-rc.15
  with:
    folder: all-blob-reports
    total: '4'
    warn-only: 'true'
~~~

[Complete example workflow](examples/playwright.yml) for an npm project with a lockfile, Playwright installed locally and four Ubuntu jobs. Copy it to `.github/workflows/` and adapt the test command. Set `total` to the effective shard count. The example selects the current attempt only. Rerun all jobs together. If you already use custom reporters, [add blob to your reporter array](INTEGRATION.md#preserve-existing-reports) and omit the example's `--reporter=blob` override.

With two of four slots absent the job summary names the missing numbers. When at least one report is available the example still attempts a merge and labels the HTML artifact `partial`. If no reports arrive, it skips the native merge. Keep producer jobs required. A complete set can include failed tests.

## Block publication

Remove `warn-only` to fail on any issue. By default, later steps require success. Avoid `always()` on publication unless you also require the check's output. To keep diagnostic HTML and restrict a later publication step, add this condition to the publication step.

~~~yaml
if: steps.shards.outputs.complete == 'true'
~~~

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

| Output | Meaning |
| --- | --- |
| `complete` | String `'true'` if selected checks passed, `'false'` if report issues were found, including in warning mode. |
| `issue-count` | Count of diagnostics. A faulty report can cause multiple issues. |

Invalid input or an unavailable directory always fails and may leave outputs unset. Never infer completeness from an empty output. [Troubleshooting](INTEGRATION.md#partial-reports) · [Reader limits](FORMAT.md)
