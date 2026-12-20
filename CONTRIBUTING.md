# Contributing

Run these commands from the project root with Python 3.10 or newer.

~~~sh
python -m unittest discover -v
python scripts/verify_logs.py
python build.py --release dist
python dist/playwright-shard-check.pyz --demo
~~~

Run `ruff check .` and `ruff format --check .` with Ruff 0.17.7. Reproduce bugs through a CLI or Action input first. Add a failing regression test, fix it and rerun the suite. Keep valid failures, skipped tests and empty shards distinct from missing reports.

The checker lives in `src/`, development tools in `scripts/` and regression tests in `tests/`. For format changes, run the [version probes](docs/evidence/FIELD-NOTES.md) and [workflow replay](docs/evidence/REPOSITORIES.md). Use public or synthetic fixtures and keep private reports out of bug submissions.

## Reproduce a compatibility issue

Use a fresh checkout. The offline suite above needs no Node.js or browser. For a real producer, install the version you want to test and run the probes. The native demo and version probe need no browser binaries.

~~~sh
npm install --no-save --ignore-scripts --no-audit @playwright/test@1.66.1
python scripts/demo_native.py
python scripts/compatibility.py
~~~

The [compatibility probe](scripts/compatibility.py) exercises retries, attachments, failed and empty slots, discovery and an ambiguous repeat ID. The [layout replay](scripts/replay.py) fetches eight pinned workflow files and runs local Playwright tests with their shard counts. It never executes upstream workflow code. To run it, use `python scripts/replay.py`. See the [upstream contracts and negative controls](docs/evidence/INTEGRATION-REVIEW.md).

When changing the reader, run `python scripts/benchmark.py` on a quiet machine. Compare medians from the same interpreter and hardware. Use [actionlint](https://github.com/rhysd/actionlint) on the workflows and both files in `docs/examples/*.yml` after changing YAML. New documentation must be included in `scripts/release-files.txt` for its local links to resolve in an extracted release.

## Release checklist

1. Review the license, reporting settings and supported runtimes. Install the project at the repository root.
2. Check the workflow pins, `src/shardcheck.py` version and changelog. Keep user-facing examples pinned to a verified, published revision until its replacement is available. Keep `scripts/release-files.txt` in sync with the intended source distribution.
3. Build from a clean checkout and check all three files with the newly generated `dist/SHA256SUMS`. The [published checksums](docs/PRERELEASE.md) apply only to their exact tag. Test the Action ZIP in a separate repository.
4. Dispatch **Shard checker** and collect [hosted evidence](docs/VALIDATION.md#required-hosted-evidence) on Windows and Linux. Compare all three downloads with a local build of the same commit. Tag releases with `v` followed by the version.
5. Attach the CLI, source ZIP, Action ZIP and `SHA256SUMS` to the GitHub prerelease. After publication, download each asset, check the bytes and rerun the demo. Update release links, checksums, example pins and recorded results in a follow-up commit. The workflows have no release-write permission. Keep the prerelease designation pending independent pilot feedback.
