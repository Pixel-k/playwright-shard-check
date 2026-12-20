# Command-line reference

## Try it

Use Python 3.10 or later. On Ubuntu substitute `python3` for `python`. The checker uses the standard library and needs no GitHub token.

1. [Download the standalone CLI](https://github.com/Pixel-k/playwright-shard-check/releases/download/v0.1.0-rc.16/playwright-shard-check.pyz) and [check its SHA-256 digest](PRERELEASE.md#verify-the-downloads).
2. Run these commands in the directory containing the download.

~~~sh
python playwright-shard-check.pyz --version
python playwright-shard-check.pyz --demo
~~~

The offline demo intentionally produces a duplicate, a missing shard and a missing test ending. It exits 0 when the checks detect the expected problems.

From a source checkout use `python src/shardcheck.py` with the same flags. To build your own standalone archive, run `python build.py` and use `python dist/playwright-shard-check.pyz`.

## Development options

Build from [the development checkout](https://github.com/Pixel-k/playwright-shard-check/tree/374ff2cde2315cb18b5379c36df8be9706736868) for these additions. They are absent from the published rc.16 download.

| Task | Command or option |
| --- | --- |
| Generate an [independent inventory](INVENTORY.md#one-command-discovery) | `--discover plan.json -- --project=chromium` in a trusted project |
| Generate and check [named jobs](NAMED-SUITES.md#generate-a-plan-from-discovery) | `--discover east.json --suite east.zip -- --grep=east` per job, then `reports --suite-plan east.json --suite-plan west.json` |
| Use a [planner's complete index array](RERUNS.md) | `reports --total '[1,2,3]'` |
| Reject [wrong-project reports](ACTION.md#dynamic-matrices-and-project-names) | `reports --total 2 --expect-project 'wave-*-web' --expect-project root-web` |

## Check a real run

Download a single suite's blob artifacts into a fresh, flat directory. Supply the count from the producer jobs independently of the files that arrived. Run before Playwright extracts its own files. In Bash, the following stops if the check fails. If producers use different test roots, [configure the native merge](INTEGRATION.md#different-test-roots-on-windows-and-linux).

```sh
python playwright-shard-check.pyz reports --total 4 --strict &&
  npx --no-install playwright merge-reports --reporter=html reports
```

In Windows PowerShell, check each program's exit code explicitly. This example propagates both checker and merge failures from a script.

~~~powershell
python playwright-shard-check.pyz reports --total 4 --strict
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
npx --no-install playwright merge-reports --reporter=html reports
exit $LASTEXITCODE
~~~

## Choose a check

| Mode | What a pass establishes |
| --- | --- |
| `--suite-plan plan.json` | Matches each named ZIP against planned files and optional projects and test IDs. Requires an outcome per planned ID, even on failed runs. Implies strict. |
| `--total 4` | Exactly one readable header for each slot 1 through 4, all reporting total 4. |
| Add `--strict` | Checks event order, test and run statuses, attempt pairing, config shard numbers when present and consistent run tags. For blob v2, a passing run must report every declared test. |
| Add `--inventory plan.json` | Also checks that every independently listed test ID has a reported outcome and no unexpected IDs were added. Implies strict. |
| Add `--unique-tests` with inventory | Each expected ID appears on one shard. Retries on that shard are fine. Leave off for shared setup. |
| Add `--github-run 12345` | Requires the numeric GitHub run ID in every report. Catches an entirely stale set. Implies strict. |
| Add `--expect-config playwright.app.config.ts` | Requires the recorded config path on numbered reports or every named suite. Catches swaps across configurations. Implies strict. |
| Add `--run-id 781-2-web` | Also requires that exact string in `config.metadata.shardcheckRun` on every report. Implies strict. [Producer setup](INTEGRATION.md). |

A failed or empty test job can write a complete report. Keep the producer jobs required. Inventory checks reported test IDs only. The checker cannot verify code coverage, attachment integrity or authenticity. Strict checks depend on internal report formats. Try the check on a known-good run after upgrading Playwright. [Read the exact limits](FORMAT.md).

## Optional test inventory

All four shards passed in a [real Playwright run](evidence/INVENTORY-LINUX.md), but one had excluded a test. The merge showed 56 passes. The independent inventory caught the missing 57th test.

In a trusted checkout, generate the [test plan](INVENTORY.md) independently, using the same selectors as the producers. Run discovery without sharding. Export the reporter only once. Existing files are never overwritten.

```bash
set -e
python playwright-shard-check.pyz --export-reporter inventory.cjs
SHARDCHECK_INVENTORY=plan.json npx --no-install playwright test --forbid-only --list --reporter=./inventory.cjs
# Run the planned shards and collect their ZIPs in reports/ before this step.
python playwright-shard-check.pyz reports --total 4 --inventory plan.json
```

The example assumes the matching ZIPs are already in `reports`. See [setup, PowerShell, CI, and ID lookup](INVENTORY.md) to extract the bundled reporter and check a fresh run. Skipped or failed outcomes count as reported. Keep producer jobs required.

**Can a full inventory still hide duplicate work?** In a [side-by-side comparison](evidence/COMPARISON.md), Playwright reported five passes for four planned tests. All four were present. Adding `--unique-tests` identified the extra execution on shards 1 and 2. Use the Action input `unique-tests: 'true'` with `inventory` for the same check.

## Merging a setup report too?

If the merge always includes one unsharded setup ZIP, require it by name in the same folder.

~~~sh
python playwright-shard-check.pyz all-blob-reports --total 8 --unsharded report-setup.zip
~~~

For the Action, set `unsharded: report-setup.zip` under `with`. This enables strict checks and requires all eight numbered shards plus the setup report. [Conditional jobs and multiple files](INTEGRATION.md#setup-and-other-unsharded-reports) need a list from the job plan. Inventory and unique ownership apply only to numbered shards.

## Already using another reporter?

Keep the current reporters in your Playwright config and add `['blob']` to the array. In our [Linux CTRF trial](evidence/CTRF.md), passing `--reporter=blob` on the test command silently removed the existing CTRF output. Reserve the inventory reporter override for the separate `--list` command.

~~~ts
// Example for a project already using a list reporter and JUnit
reporter: [['list'], ['junit', { outputFile: 'results.xml' }], ['blob']],
~~~

Save the existing report and the blob ZIP after each job. Give each artifact a distinct name. See [three adoption trials](evidence/ADOPTION.md) for failed setups, early stopping and two green merges with missing tests.

## CLI contract

```sh
python playwright-shard-check.pyz reports --total 4 --json
python playwright-shard-check.pyz reports --workflow .github/workflows/tests.yml
python playwright-shard-check.pyz --help
```

| Exit | Meaning |
| --- | --- |
| 0 | All selected checks passed. |
| 1 | Report issues. Review diagnostics before merging. |
| 2 | Invalid arguments, unavailable folder or unsupported workflow input. |

`--json` writes one object on exits 0 and 1, for example `{"expected": 4, "issues": ["missing shard 2"]}`. Exit 2 writes diagnostics to stderr. Check the exit code before parsing stdout. In named mode, `expected` counts planned ZIPs. In numbered mode it counts numbered slots, excluding any required setup companions. Issue wording may change. A single invalid ZIP can produce several diagnostics, including a missing slot.

Run `--version` or `--help` separately from a check. Place `--` immediately before a directory whose name starts with a dash. Conflicting repeated values for a single option exit 2. Repeat `--unsharded` for distinct required ZIPs. Use exactly one of `--total` (1–1024), `--suite-plan` or `--workflow`. The latter is a text shortcut for one pair of adjacent, equally indented literal arrays such as `shardIndex: [1, 2]` and `shardTotal: [2]`. `shard` also works in place of `shardIndex`. The shortcut rejects ordinary sibling `include` and `exclude` entries. It does not parse YAML or resolve expressions, conditions or overrides. Use the effective job count for production gates. For example, [only one of three sampled workflows](evidence/ADOPTION-16.md#numbered-shards) used the exact array shape the shortcut recognizes. If your planner selects zero jobs, skip the checker and merge together.
