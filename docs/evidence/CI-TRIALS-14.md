# Can a merged Playwright report hide a missing test?

Yes. A missing upload and an incomplete ZIP need different evidence. A numbered plan caught a missing upload in a real [Nextcloud Photos run](https://github.com/nextcloud/photos/actions/runs/50560070177). Independent test lists caught omissions inside files that were still present.

## What we verified

We matched the SHA-256 digests of [46 GitHub Actions artifacts](CI-ARTIFACTS-14.txt) from nine runs across five additional projects. The five manifests now cover 181 artifacts, 38 runs and 22 repositories. Artifact retention varies. These examples do not measure incident rates.

The producers ran on Ubuntu. We replayed their published inputs locally with Playwright, checked pinned configuration and used both the release CLI and the composite Action shell on Windows and Ubuntu under WSL. No upstream workflow ran our checker. Only the Nextcloud Photos partial merge below was observed in the original inputs. All controlled changes used local copies.

| Project | What happened | Evidence needed |
| --- | --- | --- |
| [Nextcloud Photos](NUMBERED-14.md#nextcloud-photos) | The first producer ran out of memory. The merge succeeded with 93 results from slot 2. The workflow summary correctly failed. Two other runs were intact. | A two-slot matrix. Keep the partial HTML for diagnosis and mark it incomplete. |
| [Carbon Design System](NUMBERED-14.md) | An older four-slot set kept the same 425 IDs while hiding two flaky outcomes from the intended run. | Pin the source GitHub run. |
| [Playwright QA Showcase](NUMBERED-14.md) | A duplicated shard preserved 28 expected outcomes and lost 14 original ID and outcome pairs. | Verify the two slot numbers. |
| [OpenMetadata](OPENMETADATA.md) | Two one-test omissions and a seven-test exchange passed file and project checks. The exchange retained every rendered ID and outcome. | Compare each ZIP with scheduler test IDs plus independently discovered dependencies. |
| [Agentic Playwright Suite](ELLA.md) | A dropped test and a replacement ID passed file and project checks. | Use independent discovery for each project and include shared authentication. |

## Checks per OS and interface

| Input group | Exit 0 | Exit 1 | Exit 2 |
| --- | ---: | ---: | ---: |
| [Previous comparisons](CI-TRIALS-13.md) | 45 | 65 | 1 |
| Numbered jobs | 5 | 12 | 0 |
| Named jobs with independent IDs | 3 | 5 | 0 |
| Same five altered sets with file and project checks only | 5 | 0 | 0 |
| **Total** | **58** | **82** | **1** |

Each of the 141 inputs was checked separately with both interfaces. The five weaker controls deliberately demonstrate undetected substitutions or omissions. The earlier comparisons include four generated producer fixtures. The invalid plan returned 2 without setting Action outputs. We verified `complete` and `issue-count` for report decisions.

## Same-file selection without ZIP editing

On both operating systems, we used Playwright 1.66.1 and [four upstream EventEmitter tests](https://github.com/microsoft/playwright/blob/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/library/events/add-listeners.spec.ts). We exported the reporter from the packaged checker. The [discovery example](../NAMED-SUITES.md#generate-a-plan-from-discovery) produced two disjoint ID sets from the same file and project. A full selection passed and merged with four expected results. Swapping the ZIPs kept all four results and produced two assignment issues. Running only EE-005 from the first pair produced three expected results and one missing ID. Warning mode exited 0 with `complete=false` and `issue-count=1`. Blocking mode exited 1.

Always check fresh downloads before native merge. Reusing the directory after generating the JSON report left a `resources` subdirectory, which correctly triggered an additional issue. We repeated the checks with separate merge copies.

## Limits

A successful check establishes the selected plan's presence and completed attempts. Test failures and skips are recorded outcomes. A trusted plan must account for project dependencies, retries and filters. Test IDs can change with the selected version, test names or configuration. File and project plans without IDs retain the earlier behavior. No check authenticates artifact contents.
