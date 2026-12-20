# Release notes

## v0.1.0-rc.17 · Discovery, project checks and partial reruns

- Generate a [numbered inventory](docs/INVENTORY.md#one-command-discovery) or [named suite plan](docs/NAMED-SUITES.md#generate-a-plan-from-discovery) with `--discover` in a trusted checkout. Named discovery includes project names when available. Pass separate plan files directly to the CLI or Action.
- Use `--expect-project` or `expect-project` to reject [same-slot swaps](docs/evidence/CROSS-MATRIX-17.md) across differently named projects sharing a run and config.
- Supply a full JSON shard index array as `total`. The [partial rerun example](docs/RERUNS.md) uses GitHub job history to avoid stale reports when a new upload is missing. Staging rejects uploads attributed to a copied job that did not execute again.

## v0.1.0-rc.16 · Inventory collisions and attachment checks

- Inventory discovery rejects duplicate test IDs before emitting a misleading plan. If you use the standalone CLI to export the reporter, export it to a fresh path before replacing your older copy.
- Strict checks reject attachment events that identify the wrong test or an inactive attempt. Default header checks are unchanged.
- Action summaries include counts for missing test IDs, suite files and unexpected reports. Invalid input errors use the public input names. Outputs and exit codes are unchanged.
- The standalone CLI archive now includes the MIT license. The CI jobs exercise the packaged Action on Windows and Linux.
- The [guides](docs/README.md) cover report selection, single-file verification, focused tests and diagnostic HTML. The example pins the published rc.16 commit, rejects focused tests and uploads HTML only after a successful merge.

## v0.1.0-rc.15 · Smaller Action install and a reproducible merge demo

- Install the Action from a six-file bundle. See affected shards and recovery guidance in the job summary. The [example workflow](docs/examples/playwright.yml) labels partial reports and skips empty merges.
- Compare the same 28 passes across two different inputs with the [interactive and native demos](docs/DEMO.md).
- Source users should run `python src/shardcheck.py` and find the reporter at `src/inventory.cjs`. Replace the entire vendored Action directory when upgrading. CLI flags, the standalone filename and the default blocking policy are unchanged.
- Find the reference guides in `docs/` and earlier experiments in `docs/evidence/`.

## v0.1.0-rc.14 · Per-job test IDs and faster warm scans

- Named plans accept `tests` keyed by ZIP. Check individual omissions and substitutions with the same files and project names. Require completed outcomes even on failed runs when IDs are supplied. Existing file-only plans keep their behavior.
- Export the bundled `inventory.cjs` and set `SHARDCHECK_SUITE` during independent discovery to [generate a named plan](docs/NAMED-SUITES.md#check-individual-tests).
- Reduce allocations while checking compact test, step and log events. [Measured timings](docs/evidence/RESEARCH.md#warm-performance-in-rc14) include repeat scans and whole CLI launches.
- Add [real workflow examples](docs/evidence/CI-TRIALS-14.md) including a published partial report and shared setup tests across named jobs.

## v0.1.0-rc.13 · Faster startup and named suites

- Check unsharded jobs with `--suite-plan FILE` or Action input `suite-plan`. An independent file list can detect a substitution that leaves all counts unchanged. Use project names when browsers share files. [Guide and limits](docs/NAMED-SUITES.md) · [workflow trials](docs/evidence/CI-TRIALS-13.md)
- Shorten [CLI startup](docs/evidence/RESEARCH.md#cli-startup-in-rc13) by parsing exact options and loading archive modules on demand. Numbered report checks keep their existing defaults.
- Combining `--help` or `--version` with validation options now fails as an input error. Pass values beginning with a dash as `--option=value`. Repeat single-valued options only with the same value. Place `--` before the directory when needed.

## v0.1.0-rc.12 · Small suites and reproducible downloads

- Share the read buffer across the header and event stream. Speed up compact test attempts while preserving lifecycle, status and identity checks. [Measured timings](docs/evidence/RESEARCH.md) include separate CLI startup tests.
- Conflicting duplicate values for single-valued CLI options now exit 2. Repeating the same value is allowed. `--unsharded` remains repeatable for distinct required files.
- The Action skips Python site initialization. The [integration guide](docs/INTEGRATION.md) covers mixed Windows and Linux roots and shared browser configs.
- Build the CLI, versioned sources and checksums with `python build.py --release dist`. The packaging job rebuilds the downloads from their own source ZIP. See [prerelease notes](docs/PRERELEASE.md) and [new trials](docs/evidence/CI-TRIALS-12.md).

## v0.1.0-rc.11 · Check suite and run identity

- Pin an entire GitHub run with `--github-run` and a numbered suite with `--expect-config`. The Action inputs are `github-run` and `expect-config`. See the [integration guide](docs/INTEGRATION.md#use-metadata-already-in-the-zip).
- Speed up unscoped output while preserving strict JSON validation. See the [measurements](docs/evidence/RESEARCH.md) and [four additional workflow trials](docs/evidence/CI-TRIALS-11.md).
- Both modes reject extra `.jsonl` members. Strict mode rejects duplicate v2 declarations and unsupported explicit blob versions. A blank CLI directory fails instead of defaulting to the working directory. File read errors now remain fatal in Action warning mode.
- Target Windows and Linux in the candidate workflows. The upstream pilot verifies both metadata pins, and Playwright writes the merged JSON directly to disk.

## v0.1.0-rc.10 · Mixed runs and setup reports

- Strict mode detects conflicting GitHub run URLs already recorded by Playwright. Use `--run-id` for attempt isolation.
- Require unsharded setup reports alongside numbered ZIPs with `--unsharded` or the `unsharded` Action input.
- Accept `shard` as an alternative to `shardIndex` in the literal matrix shortcut.
- Speed up test-scoped logs and interleaved steps. See [measurements](docs/evidence/RESEARCH.md) and [seven upstream runs](docs/evidence/CI-TRIALS.md).

## v0.1.0-rc.9 · Short tests and reporter compatibility

- Decode compact test begin and end records without allocating their outer dictionaries. The full decoder still checks additional fields and rejects repeated keys. See [timings](docs/evidence/RESEARCH.md).
- Add Windows and Linux [adoption trials](docs/evidence/ADOPTION.md) and guidance for preserving existing reporters. CLI options, exit codes and inventory format are unchanged.

## v0.1.0-rc.8 · Large inventories and Mac report handling

- Reduce [peak memory](docs/evidence/RESEARCH.md) for large projects and repeated IDs. Load inventory support only when selected.
- Add a troubleshooting hint for invalid ZIPs named like macOS sidecars. Valid hidden reports remain eligible.
- Replay [two Apple Silicon fixtures](docs/VALIDATION.md) and add native Mac producer jobs for both architectures. Hosted execution is pending.

## v0.1.0-rc.7 · Faster strict scans

- Reuse validated step prefixes while the matching attempt is active. Decode compact log strings directly. Other layouts still use the full JSON decoder.
- Expand the offline benchmark to include logs, step-heavy tests and short tests with inventory checks. [Timings and tradeoffs](docs/evidence/RESEARCH.md#rc7--scan-performance) include separate CLI measurements.
- No new options or dependencies. Header-only checks and exit codes retain their previous behavior.

## v0.1.0-rc.6 · Overlapping shards and missing outcomes

- Add `--unique-tests` and the corresponding Action input with an inventory. Leave disabled when setup runs on multiple shards.
- Strict checks now reject invalid test statuses and undeclared results in blob v2. Passing v2 runs must have an outcome for every declaration. Check a known-good run before enabling strict mode.
- Add troubleshooting hints to CI summaries without exposing IDs. Compare [five real sharding scenarios](docs/evidence/COMPARISON.md) across three checkers and the native merger.
- Source installations now need `inventory.py` alongside `shardcheck.py` and `blobcheck.py`. The Python archive includes all three.

## v0.1.0-rc.5 · Optional test inventory

- Generate a versioned manifest with the bundled Playwright reporter. Check it with `--inventory` or the Action's `inventory` input. Existing checks remain opt-in and unchanged without a manifest.
- Compare distinct completed test IDs in one pass over the reports. Retry results, shared setup and reported skips do not inflate membership. Resolve an ID locally with `SHARDCHECK_FIND_ID`.
- The candidate workflow checks both an intact suite and a producer with a mismatched filter. [Windows](docs/evidence/INVENTORY-WINDOWS.md), [WSL](docs/evidence/INVENTORY-LINUX.md) and [edge-case](docs/evidence/INVENTORY-EDGES.md) findings document the distinction between no outcome and a failing outcome.

Use the [inventory guide](docs/INVENTORY.md) before making this a required check. Hosted verification remains pending.

## v0.1.0-rc.4 · Incomplete test attempts

- Strict mode now catches missing test endings even in ZIPs with a valid report ending. It matches concurrent and retried attempts by their IDs and flags orphan step events.
- The demo compares headers and strict mode on intact reports, a copied shard and a missing test result. Use `python playwright-shard-check.pyz --demo`.
- The compatibility probe removes one test ending from a real retry report. The [measurement notes](docs/evidence/RESEARCH.md) include the Clock regression and scanner timings.

The fast header check and JSON fields are unchanged. A strict check may now reject reports that passed earlier releases. No hosted release has been verified.

## v0.1.0-rc.3 · Real suite validation

- Strict mode now rejects mixed producer keys without requiring a CLI flag. Reports without keys still work together. Pin an expected ID to detect a uniformly stale set.
- Exercised 77 distinct upstream cases across four projects. In Turbo, a duplicated shard concealed five missing tests.
- Replaced the synthetic artifact pilot with 57 pinned Playwright tests. Packaging now depends on the upstream pilot and the replay. macOS, Windows and Ubuntu jobs must each verify complete and incomplete downloads and the native merge.
- Added LF checkout rules for workflows and source files. The offline matrix tests legacy Python 3.10 and current Python 3.15.

Local candidate only. See [validation status](docs/VALIDATION.md) before publishing.

## v0.1.0-rc.2 · Linux and performance

- Reuse a JSON decoder, buffer strict event reads and reuse directory entry metadata. The [WSL measurements](docs/evidence/RESEARCH.md) include the full benchmark procedure.
- Validate the plan once for both the CLI and GitHub Action. The workflow shortcut rejects named pipes and common matrix overrides. Supply the effective count with `--total` when this happens.
- Run the composite Action on Linux when only `python3` is on PATH. POSIX tests exercise symlinks, FIFOs and multiline filenames.
- Regenerate synthetic shards only once per unique width during replay. Use `--fresh` for independent generation. The CLI never caches user reports.

This is a prerelease. Local tests on Windows and WSL 2 do not certify hosted GitHub runners.

## v0.1.0-rc.1 · Release candidate

Verify shard numbers in Playwright blob ZIPs before merging. A local preflight catches a duplicated slot even when the native merged pass count stays unchanged.

- Run the standalone Python archive with `--demo` or check a directory with `--total N`.
- Use `--strict` for event checks and `--run-id` for explicitly tagged builds.
- Review failed and partial reports with the GitHub Action, warning mode, outputs and job summary.
- Reproduce the findings using eight pinned workflow layouts and three Playwright releases.

**Migration from the prototype.** Use the bundled archive or keep shardcheck.py and blobcheck.py together, plus demo.py for the demo. Uppercase ZIP extensions, nested directories and symlinks fail. The optional workflow reader requires adjacent literal arrays. Strict mode has explicit size and event limits. Existing JSON keys and exit codes are preserved.

**Limitations.** Only one flat report family per invocation. No test inventory, authenticity, attachment or whole-run success guarantee. Local Windows validation is complete for the documented probes. Hosted runners and independent adoption remain to be verified.
