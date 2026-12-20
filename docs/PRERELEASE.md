# Playwright Shard Check v0.1.0-rc.15

Check the shard numbers inside Playwright blob reports before merging. Start in warning mode to keep partial HTML reports available. The checker needs Python 3.10+. The GitHub Action also uses Bash.

| Download | Use |
| --- | --- |
| `playwright-shard-check-action-0.1.0-rc.15.zip` | Extract into `.github/actions` and follow the [Action guide](ACTION.md). |
| `playwright-shard-check.pyz` | Run the standalone CLI with Python. |
| `playwright-shard-check-0.1.0-rc.15.zip` | Browse the source, open `docs/demo.html` or reproduce the real merge with `scripts/demo_native.py`. |

## Verify the downloads

Place all three downloads and `SHA256SUMS` together. Compare against the checksums from a trusted build. Hashes alone cannot authenticate a download.

Linux or Git Bash

~~~sh
sha256sum --check SHA256SUMS
~~~

Windows PowerShell

~~~powershell
foreach ($line in Get-Content -LiteralPath ./SHA256SUMS) {
    $expected, $file = $line -split '  ', 2
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $expected) {
        throw "Checksum mismatch for $file"
    }
}
~~~

## Try the checker

~~~sh
python playwright-shard-check.pyz --demo
python playwright-shard-check.pyz reports --total 4 --strict
~~~

Substitute `python3` on Linux if necessary. Use the planned shard count. Exit 0 means the selected checks passed, exit 1 reports issues, and exit 2 signals an input or configuration error. Preserve test job failures even when the reports are complete. Start the Action with `warn-only: 'true'` and check its `complete` output before publishing a report.

Use an independent inventory per browser when projects share a run and config. For named unsharded jobs supply `--suite-plan suite-plan.json` with independently selected files. A run ID cannot distinguish two attempts of one run. An explicit custom producer key can include the attempt.

## Pilot feedback

For a useful trial, check an intact set and then a separate local copy with one expected ZIP removed or one planned test filtered out. Report the OS, Python and Playwright versions, expected shard count and both exit codes. Redact private identifiers and avoid uploading raw artifacts or traces.
