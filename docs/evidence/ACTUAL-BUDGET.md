# Actual Budget VRT holdout

The published RC10 command accepted two intact sets and rejected all five incomplete, duplicated or mixed sets on Windows 11 and Ubuntu under WSL2. Playwright 1.61.1 returned success on all seven local HTML merges. The most revealing control replaced the second of three slots with an unmodified copy of the first ZIP. The native report still showed 245 distinct test IDs and 245 expected results, but 82 of the published test ID and outcome pairs were absent. We repeated all seven checker cases with rc.11 on both platforms, including both identity checks on intact sets.

## Independent inputs

Actual Budget's [VRT workflow](https://github.com/actualbudget/actual/blob/8dc3106c9bcf517a16d0cbb36c18edc28a7bf616/.github/workflows/e2e-test.yml#L286-L380) uploads blobs for one day and merges them as HTML. Its [other successful run's workflow](https://github.com/actualbudget/actual/blob/ec67d42d0a7f29f21b77e84ac954fa6cbf70e9b5/.github/workflows/e2e-test.yml#L286-L380) matched byte for byte. The [first](https://github.com/actualbudget/actual/actions/runs/50547379644) and [second](https://github.com/actualbudget/actual/actions/runs/50543450130) successful runs each provided three blobs and an independent merged report. A [cancelled run](https://github.com/actualbudget/actual/actions/runs/50541444308) published only shard 1 of 3. The workflow skips its merge on cancellation.

The [manifest](CI-ARTIFACTS-11.txt) lists each download and SHA-256 digest. A dash marks an unrecorded commit for an HTML artifact. We downloaded through [nightly.link](https://nightly.link/) and verified GitHub's SHA-256 before reading ZIP entries. Each inner ZIP contained only report.jsonl. No project code or HTML was executed.

## Results

The replay ran the packaged RC10 Python app with --strict --total 3 --json, then invoked Playwright 1.61.1 via Node 24.24.0 with merge-reports --reporter html ./all-blob-reports. The runs came from Ubuntu 22.04. Local merges on Windows 11 and Linux WSL2 had matching results. Both intact merges matched their published aggregate stats and all 245 sorted test ID and outcome pairs.

| Inputs | Native total, all expected | RC10 exit and finding |
| --- | ---: | --- |
| First intact run | 245 | 0, clean |
| Second intact run | 245 | 0, clean |
| Remove shard 2 | 163 | 1, missing 2 |
| Copy shard 1 over 2 | 245 | 1, duplicate 1 and missing 2 |
| Replace 2 with second run's 2 | 245 | 1, mixed GitHub run URLs |
| Add extra copy of 1 | 327 | 1, duplicate 1 |
| Cancelled run, as published | 82 | 1, missing 2 and 3 |

The mixed-run control matched even the published ID and outcome pairs. The run metadata exposed the substitution. Controls used byte-preserving copies, with only placement and names changed. The partial-run merge was local and has no upstream merged report for comparison. The comparison for that row uses the first successful run as a reference only. These results establish local behavior on real data, with no claim of an upstream incident or deployment.
