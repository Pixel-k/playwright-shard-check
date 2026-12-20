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

## Release checklist

1. Review the license, reporting settings and supported runtimes. Install the project at the repository root.
2. Check the pins in both workflows and the version in `src/shardcheck.py`, the changelog and the Action and prerelease guides. Keep `scripts/release-files.txt` in sync with the intended source distribution.
3. Build from a clean checkout and verify the downloads using the [prerelease notes](docs/PRERELEASE.md). Test the Action ZIP in a separate repository.
4. Dispatch **Shard checker** and collect [hosted evidence](docs/VALIDATION.md#required-hosted-evidence) on Windows and Linux. Compare all three downloads with a local build of the same commit. Tag releases with `v` followed by the version.
5. Attach the CLI, source ZIP, Action ZIP and `SHA256SUMS` to the GitHub prerelease. Verify the downloads and rerun the demo. The workflows have no release-write permission. Keep the prerelease designation pending independent pilot feedback.
