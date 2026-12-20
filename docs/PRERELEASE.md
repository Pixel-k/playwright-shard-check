# Playwright Shard Check v0.1.0-rc.17

Check the shard numbers inside Playwright blob reports before merging. Start in warning mode to keep partial HTML reports available. The checker needs Python 3.10+. The GitHub Action also uses Bash.

These are the [rc.17 downloads](https://github.com/Pixel-k/playwright-shard-check/releases/tag/v0.1.0-rc.17). A build from the current default branch may differ. To use the hosted Action, follow the [installation guide](ACTION.md). You do not need to download any files for that option.

## Verify the downloads

Download only the file you need. Compare its full SHA-256 digest to the matching entry in the [release checksums](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.17/SHA256SUMS). The source ZIP is the versioned distribution. GitHub's automatic source archives have different hashes.

| Download | Filename |
| --- | --- |
| [CLI](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.17/playwright-shard-check.pyz) | `playwright-shard-check.pyz` |
| [Source and offline demo](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.17/playwright-shard-check-0.1.0-rc.17.zip) | `playwright-shard-check-0.1.0-rc.17.zip` |
| [Local Action](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.17/playwright-shard-check-action-0.1.0-rc.17.zip) | `playwright-shard-check-action-0.1.0-rc.17.zip` |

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

## Upgrade from rc.16

- **Hosted Action** — Replace the `uses` line with the [rc.17 reference](ACTION.md#add-the-check-to-an-existing-workflow). Existing inputs and outputs still work. Add [project filters](ACTION.md#dynamic-matrices-and-project-names) when multiple matrices share a run and config.
- **Local Action** — Extract to a fresh directory. Review and replace the entire Action directory including its license and `src/`.
- **CLI** — Run `python playwright-shard-check.pyz --version` and expect `shardcheck 0.1.0-rc.17`. Try [one-command discovery](INVENTORY.md#one-command-discovery) in a trusted project.
- **Reporter** — If you use a custom reporter chain, export the new reporter to a fresh path and replace the previous copy. Regenerate all [named plans](NAMED-SUITES.md#generate-a-plan-from-discovery) together so they agree on optional fields.
- **Partial reruns** — Copy both [example files](RERUNS.md#install). A previously uploaded ZIP cannot replace a missing report from a rerun.

## Try the checker

~~~sh
python playwright-shard-check.pyz --demo
python playwright-shard-check.pyz reports --total 4 --strict
~~~

Substitute `python3` on Linux if necessary. Use the planned shard count. Exit 0 means the selected checks passed, exit 1 reports issues, and exit 2 signals an input or configuration error. Preserve test job failures even when the reports are complete. Start the Action with `warn-only: 'true'` and check its `complete` output before publishing a report.

Use an independent inventory per browser when projects share a run and config. For named unsharded jobs supply `--suite-plan suite-plan.json` with independently selected files. A run ID cannot distinguish two attempts of one run. An explicit custom producer key can include the attempt.

## Pilot feedback

For a useful trial, check an intact set and then a separate local copy with one expected ZIP removed or one planned test filtered out. Report the OS, Python and Playwright versions, expected shard count and both exit codes. Redact private identifiers and avoid uploading raw artifacts or traces.
