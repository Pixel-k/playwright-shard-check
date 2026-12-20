# Check named suites before merging

Use `--suite-plan` when CI assigns files or projects to jobs without using Playwright's `--shard`. For ordinary numbered shards, use `--total`. For numbered shards plus a setup ZIP, see [required companions](INTEGRATION.md#setup-and-other-unsharded-reports).

If an entire test can disappear while its file remains, [include test IDs](NAMED-SUITES.md#check-individual-tests). Start with warning mode and make sure discovery includes shared setup jobs.

## Supply the expected selection

Make a plan from the job matrix, the producer's effective file selection or a separate discovery step at the same revision. Account for dependencies, filters, conditional jobs and the retry policy. Save this as `suite-plan.json` outside the report directory.

~~~json
{
  "version": 1,
  "suites": {
    "accounts.zip": ["accounts/login.spec.ts", "accounts/reset.spec.ts"],
    "billing.zip": ["billing/invoice.spec.ts"]
  }
}
~~~

Keep one directory per artifact until you have confirmed which job produced each ZIP. Give each planned job a unique lowercase `.zip` filename before flattening. Keep unexpected uploads visible or fail during staging. Never construct the expected list by enumerating received reports. The [OpenObserve walkthrough](evidence/OPENOBSERVE-PLAN.md) includes a tested staging script.

~~~sh
python playwright-shard-check.pyz reports --suite-plan suite-plan.json --json
~~~

In the composite Action, omit `total` and supply the plan path. Stage the ZIPs in `reports/` and the independently generated `suite-plan.json` outside that folder.

~~~yaml
- uses: Pixel-k/playwright-shard-check@28af783e8318589dda63f8b552194b715254e361 # v0.1.0-rc.17
  id: suites
  with:
    folder: reports
    suite-plan: suite-plan.json
    github-run: ${{ github.run_id }}
    warn-only: 'true'
~~~

Only set `github-run` if producers record the expected GitHub URL. It cannot separate attempts of one run. Use `run-id` with a shared producer key to bind the attempt. `expect-config` checks every named ZIP. A valid plan implies strict checks. Missing, extra or mismatched reports return 1. In warning mode inspect `steps.suites.outputs.complete`. An invalid plan returns 2 even in warning mode.

## When browsers run the same files

Add `projects` if the file lists coincide or project identity matters. List the exact Playwright project names for every ZIP, including dependencies that provide tests. The names come from `onProject`, so a browser engine name may differ from the configured project name. In [three real browser matrices](evidence/ADOPTION-16.md#named-jobs), Firefox and WebKit selected identical files. Without project names or distinct planned IDs, those plans were ambiguous. The Action rejects an ambiguous plan even in warning mode.

~~~json
{
  "version": 1,
  "suites": {
    "a.zip": ["ui.spec.ts"],
    "b.zip": ["ui.spec.ts"]
  },
  "projects": {
    "a.zip": ["chromium"],
    "b.zip": ["firefox"]
  }
}
~~~

If two jobs have the same files and projects, use their independently selected IDs. The checker rejects plans in which two ZIPs have identical sets for all supplied fields.

## Check individual tests

Add `tests` to the plan. Its keys must exactly match `suites`. Each value is a nonempty list of unique [Playwright test IDs](https://playwright.dev/docs/api/class-testcase#test-case-id) up to 512 characters each. The example uses short illustrative IDs.

~~~json
{
  "version": 1,
  "suites": {"east.zip": ["a.spec.ts"], "west.zip": ["a.spec.ts"]},
  "tests": {"east.zip": ["shared", "first"], "west.zip": ["shared", "second"]}
}
~~~

Each ZIP must declare exactly its planned IDs. Each must have a completed attempt, even if the overall run failed, timed out or was interrupted. A reported skip counts. Retries are allowed and both jobs can include the same setup ID. An ID arriving only in the wrong ZIP fails. Diagnostics report counts without printing test IDs, file paths from inside reports or test titles.

### Generate a plan from discovery

Use the same revision, Playwright version, configuration, project selection, dependencies and filters as the producer. Run [`test --list`](https://playwright.dev/docs/test-cli) separately before execution. Do this in a trusted producer environment because discovery loads test code. Record the intended selection before any retry narrows it. Use [`--forbid-only` during discovery and execution](INVENTORY.md#1-list-the-tests-independently) to reject accidental focus.

[Download the CLI](PRERELEASE.md#verify-the-downloads) and run one command per planned job. These examples select two pairs of tests in [the same Playwright source file](https://github.com/microsoft/playwright/blob/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/events/add-listeners.spec.ts). Replace the filters with your own. Require each command to succeed.

~~~sh
python playwright-shard-check.pyz --discover east.json --suite east.zip -- add-listeners.spec.ts --grep 'EE-00[45]'
python playwright-shard-check.pyz --discover west.json --suite west.zip -- add-listeners.spec.ts --grep 'EE-00[67]'
~~~

Run the matching producers and stage their ZIPs as `reports/east.zip` and `reports/west.zip`. Pass both files explicitly. Never glob the received plans. If one is missing, the check must fail.

~~~sh
python playwright-shard-check.pyz reports --suite-plan east.json --suite-plan west.json
~~~

~~~yaml
- uses: Pixel-k/playwright-shard-check@28af783e8318589dda63f8b552194b715254e361 # v0.1.0-rc.17
  with:
    folder: reports
    suite-plan: |
      east.json
      west.json
~~~

Discovery records files and IDs. It also records project names when every selected project with files has a name, including dependencies. Unnamed projects omit the entire `projects` map. For consistent checks, all fragments must supply the same optional maps. Give projects names in the Playwright config if only some fragments include `projects`. See the [OpenMetadata dependency example](evidence/OPENMETADATA.md).

**Monorepos.** Run each discovery command in its producer's working directory. Use an absolute path to the CLI and a different, pre-created output directory per job. Collect those plans outside the report folder. Include dependency projects even when they use the same setup file. For instance, [MicroCloud Cluster Manager](https://github.com/canonical/microcloud-cluster-manager/blob/0c0dd5b3f3dd0f86ed278040193e9ef87c3e26b4/.github/workflows/pr.yaml#L257-L309) runs from `ui/`. Pass any nondefault configuration after `--`, for example `-- --config=playwright.nightly.config.ts --project=chromium`. Let Playwright discover generated titles and parameterized cases. Parsing test names directly from the source can miss them. For a custom filtering reporter, [export the reporter](INVENTORY.md#1-list-the-tests-independently) and set `SHARDCHECK_SUITE=east.zip` and `SHARDCHECK_INVENTORY=east.json` during listing.

## Scope and limits

- Supply version 1 JSON plans totaling at most 32 MiB and 1–1024 distinct ZIP basenames across all files. Lists must be nonempty and free of duplicates. Unknown fields and repeated JSON keys fail. Use unique names even on case-insensitive filesystems.
- Each report must be an unsharded [blob v2](FORMAT.md). The checker compares the union of top-level suite `location.file` values in each ZIP. Use paths as recorded relative to the producer root, with either slash direction. Case and path components are significant. Each file suite must declare a test. All-skipped suites still count. Leave deliberately empty jobs out of the plan and merge directory.
- Optional project sets include only projects with file suites. Files and projects are compared separately. File-only or project-only comparisons can miss omissions within a file. ID matching is per ZIP. It does not prove the mapping of each ID to a file or project inside that ZIP, authenticate metadata or check the number of retries. A complete report can contain failed tests. Preserve producer failures.
- `--expect-project`, `--inventory`, `--unique-tests` and `--unsharded` apply to numbered mode only. For a filtered retry, generate its own effective plan or rerun the full selection. [Real workflow trials](evidence/CI-TRIALS-14.md) show where each check helped.
