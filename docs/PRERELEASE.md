# Playwright Shard Check v0.1.0-rc.16

Check the shard numbers inside Playwright blob reports before merging. Start in warning mode to keep partial HTML reports available. The checker needs Python 3.10+. The GitHub Action also uses Bash.

These are the [published rc.16 downloads](https://github.com/Pixel-k/playwright-shard-check/releases/tag/v0.1.0-rc.16). A build from the current default branch may differ. To use the hosted Action, follow the [installation guide](ACTION.md). You do not need to download any files for that option.

## Verify the downloads

Download only the file you need. Compare its full SHA-256 digest to the matching entry in the [release checksums](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.16/SHA256SUMS) or this table. The source ZIP below is the versioned distribution. GitHub's automatic source archives have different hashes.

| Download | Filename | SHA-256 |
| --- | --- | --- |
| [CLI](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.16/playwright-shard-check.pyz) | `playwright-shard-check.pyz` | `02bd0df10e56f6f80cec2d4285c0ac870ae4bb52bd2f37336d24a3b6f680ec25` |
| [Source and offline demo](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.16/playwright-shard-check-0.1.0-rc.16.zip) | `playwright-shard-check-0.1.0-rc.16.zip` | `058bda5c76832b5d268d3cf6d2956665e72126efc2d89436f13d867c6a7d205e` |
| [Local Action](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.16/playwright-shard-check-action-0.1.0-rc.16.zip) | `playwright-shard-check-action-0.1.0-rc.16.zip` | `6404d5201cf3d39c3b6e0f8c944b356c3946b6736cc976b7d384ec2102a2ce77` |

### One file

For the CLI, run the appropriate command below in the download directory. For a ZIP, substitute its filename. **Stop if the digest differs.** Letter case does not matter.

~~~sh
sha256sum playwright-shard-check.pyz
~~~

~~~powershell
(Get-FileHash -LiteralPath ./playwright-shard-check.pyz -Algorithm SHA256).Hash
~~~

### All three files

Save `SHA256SUMS` alongside the three files and run `sha256sum --check SHA256SUMS` on Linux or Git Bash. In PowerShell, use the following check.

~~~powershell
foreach ($line in Get-Content -LiteralPath ./SHA256SUMS -ErrorAction Stop) {
    $expected, $file = $line -split '  ', 2
    $actual = Get-FileHash -LiteralPath $file -Algorithm SHA256 -ErrorAction Stop
    if ($actual.Hash -ne $expected) { throw "Checksum mismatch for $file" }
}
~~~

A matching hash checks the bytes against the reference you chose. Use a trusted source for that reference. The standalone archive contains the [MIT license](../LICENSE).

## Upgrade from rc.15

- **Hosted Action** — Replace the `uses` line with the [rc.16 commit pin](ACTION.md#add-the-check-to-an-existing-workflow). Inputs and outputs are unchanged.
- **Local Action** — Extract the new bundle to a fresh directory. Review and replace the entire previous Action directory, including the license and `src/`.
- **CLI** — Replace the old `.pyz` and run `python playwright-shard-check.pyz --version`. Expect `shardcheck 0.1.0-rc.16`.
- **Discovery reporter** — Updating the merge job alone leaves the old reporter in producer jobs. Run `python playwright-shard-check.pyz --export-reporter inventory-rc16.cjs`, review the new file and replace the old `inventory.cjs`. Regenerate plans. If discovery flags duplicate IDs, [check repeat suffixes and test names](INVENTORY.md#3-interpret-a-mismatch).

The source archive preserves the exact tested commit. Its embedded installation examples point to the previous release. Use the [current workflow example](https://github.com/Pixel-k/playwright-shard-check/blob/main/docs/examples/playwright.yml) for rc.16.

## Try the checker

~~~sh
python playwright-shard-check.pyz --demo
python playwright-shard-check.pyz reports --total 4 --strict
~~~

Substitute `python3` on Linux if necessary. Use the planned shard count. Exit 0 means the selected checks passed, exit 1 reports issues, and exit 2 signals an input or configuration error. Preserve test job failures even when the reports are complete. Start the Action with `warn-only: 'true'` and check its `complete` output before publishing a report.

Use an independent inventory per browser when projects share a run and config. For named unsharded jobs supply `--suite-plan suite-plan.json` with independently selected files. A run ID cannot distinguish two attempts of one run. An explicit custom producer key can include the attempt.

## Pilot feedback

For a useful trial, check an intact set and then a separate local copy with one expected ZIP removed or one planned test filtered out. Report the OS, Python and Playwright versions, expected shard count and both exit codes. Redact private identifiers and avoid uploading raw artifacts or traces.
