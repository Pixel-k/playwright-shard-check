# What a checked blob establishes

Playwright’s [blob reporter](https://github.com/microsoft/playwright/blob/main/packages/playwright/src/reporters/blob.ts) writes a newline-delimited event stream named `report.jsonl` alongside resources in a ZIP. The [event emitter](https://github.com/microsoft/playwright/blob/main/packages/playwright/src/reporters/teleEmitter.ts) serializes the config and run lifecycle. These are implementation details. Check a sample of your real reports after upgrading Playwright.

## Reader contract

`read_slot(path, total, strict=False, expected_run=None)` returns the one-based shard number. Invalid report data raises `ValueError`. ZIP, decompression and filesystem errors may propagate to the caller.

| Mode | Evidence required |
| --- | --- |
| Default | Exactly one root `report.jsonl` with stored or deflate compression and no additional lowercase `.jsonl` members at any depth. The first event must be `onBlobReportMetadata` with integer `params.shard.current` in 1 through the expected total and matching integer `params.shard.total`. Later events can be absent. |
| Strict | The header must be followed by `onConfigure`, then `onBegin`, then a terminal `onEnd`, each once. Configuration must be an object. Its shard must match the header whenever present. The directory check requires all accepted reports to agree on `metadata.shardcheckRun`. Missing and null are untagged. A supplied value must be a nonblank string. |
| Run ID | All strict checks plus an exact match on `onConfigure.params.config.metadata.shardcheckRun`. Use the same unique string on every shard of one attempt. A config tag or filename alone cannot satisfy this check. |

The [1.55.0 emitter](https://github.com/microsoft/playwright/blob/v1.55.0/packages/playwright/src/reporters/teleEmitter.ts) omits the config shard. We also observed this in 1.44.1. When it is absent, strict mode has only the header as evidence of shard number. Removing that field from a newer report defeats the cross-check. The checker does not authenticate metadata or compare source revisions.

Strict mode accepts `onProject` between configuration and begin, and `onTestBegin`, `onTestEnd`, `onStepBegin`, `onStepEnd` and `onAttach` between begin and end. It accepts `onStdIO` and `onError` in either interval. Unknown methods fail. Events must be UTF-8 JSON objects with a method and object-valued params when supplied. Duplicate keys and nonstandard numeric literals fail.

Any [FullResult status](https://github.com/microsoft/playwright/blob/main/packages/playwright/types/testReporter.d.ts) counts as a terminal result, including `failed`, `timedout` and `interrupted` as well as `passed`. A run can end with zero tests. Preserve the test job’s own exit status.

## GitHub run identity

During strict checks the directory scan compares recognized `onConfigure.params.config.metadata.ci.buildHref` values. It recognizes `https://github.com/OWNER/REPO/actions/runs/ID` with a numeric ID and an optional `/attempts/N` suffix. Repository comparison ignores case. Attempt numbers are ignored. Conflicting origins fail without printing the URLs.

Missing or unrecognized URLs supply no evidence. This cannot detect an entirely stale set or two attempts of the same run. Use `--run-id` with a unique producer key for that guarantee on trusted inputs.

`--github-run ID` requires positive decimal digits and a recognized URL with that run ID on **every** report, including unsharded ones. It compares the run only. An absent or unrecognized link fails when pinned. This is independent of `--run-id`, which checks a custom metadata string.

`--expect-config NAME` requires a nonblank `onConfigure.params.config.configFile` match on every numbered report or every ZIP in a named suite plan. Comparison is case sensitive and treats forward and backward slashes alike. No path resolution, file access or glob matching occurs. Setup companions in numbered mode can intentionally use different configs. Both options imply strict mode.

The development build's `--expect-project` implies strict mode and requires blob v2. It checks the `onProject.params.project.name` of each numbered project declaring tests. At least one pattern must match each such name. Comparison is case sensitive with only `*` matching arbitrary text. A project with no tests and a separate unsharded companion are outside this check. Different slots can legitimately declare different subsets of the allowed projects.

## Named suite plans

The [named mode](NAMED-SUITES.md) requires unsharded v2 reports and strict lifecycle checks. Each ZIP must match its planned set of file suites and optionally its nonempty projects. An unsharded report has absent or null shard data in both header and configuration. The JSON `expected` count is the number of planned ZIPs.

An optional `tests` map in the plan requires a distinct nonempty set of IDs within every ZIP. IDs can overlap across ZIPs. Every declared set must match the expected set, and each declared ID needs at least one completed attempt regardless of run status. A skip satisfies this check. A declared test without an outcome or a started attempt without an end fails. Retries do not increase the required count. Without `tests`, failed runs can include declarations without outcomes.

## Required unsharded reports

Repeat `--unsharded NAME.zip` for each required file. Names are exact and distinct. Paths and patterns are invalid. Each named ZIP must be present, have absent or null shard data in both header and configuration, and pass strict lifecycle and run identity checks. All other ZIPs must be numbered. Named reports cannot fill slots or contribute IDs to `--inventory` or `--unique-tests`.

## Test attempts

Inside the run, strict mode pairs each `onTestBegin` with an `onTestEnd` by result ID and test ID. An attempt may finish before one that started earlier. A retry has its own result ID. A step must belong to an active attempt. Since rc.16, each `onAttach` event must also identify an active attempt by test ID and result ID. [Playwright emits these events before completing the attempt](https://github.com/microsoft/playwright/blob/v1.66.1/packages/playwright/src/reporters/teleEmitter.ts#L74-L92). A late attachment can fail this check even if the native merger accepts it. The reader does not inspect the attachment bytes. Duplicate active result IDs, mismatched endings and open attempts at `onEnd` are errors. Diagnostics identify the line without printing test IDs or log contents.

Strict mode requires a [test status](https://playwright.dev/docs/api/class-testresult#test-result-status) on each ending. Valid values are `passed`, `failed`, `timedOut`, `skipped` and `interrupted`. The capital O in `timedOut` differs from the whole-run spelling.

For blob version 2, strict mode reads IDs in each project's suite entries. Duplicate declarations inside the same ZIP fail even across projects. Multiple completed attempts of the same declaration are valid. Every outcome must refer to a declaration in that ZIP. A passing run must report every declared ID. Failed, interrupted and timed-out runs can legitimately leave tests unstarted. An empty shard remains valid. Blob version 1 and unversioned streams skip this declaration check. Strict mode rejects other explicit versions, including non-integer values. The default header check ignores version. The reader retains open attempts and one membership table per current v2 ZIP. It does not pair individual step beginnings and endings.

Removing both a declaration and all its events leaves no evidence inside the ZIP. [Inventory mode](INVENTORY.md) compares outcomes with an independent manifest across all shards. With `--unique-tests`, two distinct slots reporting the same expected ID are an error.

## Scope and limits

- The metadata line is limited to 64 KiB. Strict mode limits each subsequent line to 8 MiB and the declared uncompressed stream to 512 MiB. Line limits include delimiters. Large project descriptions or logs can exceed these limits.
- The checker reads the stream without extracting files. It skips attachment contents, detailed payload schemas and test coverage. A valid lifecycle can still contain missing tests or unusable attachments. Run Playwright’s own merge as a separate check.
- Use trusted CI artifacts. The limits apply to report data. Python’s [ZIP reader](https://docs.python.org/3/library/zipfile.html) also loads the archive directory, and decoded JSON can consume much more memory than its byte length.

## Compatibility spot check

With Playwright 1.66.1 on Windows, browser-free tests produced passing, failed-with-retry, skipped-only and empty reports. All four passed strict checks. A fifth report with `metadata.shardcheckRun` set to `job:42` passed for that value and failed for `job:43`. The empty report without the field also failed when an ID was required. The checks in `test_blobcheck.py` use small synthetic ZIPs so they run without Node.
