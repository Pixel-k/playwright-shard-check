# Playwright Shard Check guides

Start with the [offline demo](DEMO.md), the [GitHub Action](ACTION.md) or the [standalone CLI](CLI.md). [Using rc.17 or upgrading from rc.16?](PRERELEASE.md) Check the download hashes and replace the discovery reporter if your producer jobs use one.

## Which reports are you merging?

| Your pipeline | What to supply |
| --- | --- |
| A planner sets the shard count or some jobs rerun separately | [Dynamic matrices and partial reruns](RERUNS.md). |
| Same slot and config across multiple matrices | [Match project names](ACTION.md#dynamic-matrices-and-project-names). |
| One suite split with `--shard=1/4` through `4/4` | [Four expected slots](ACTION.md), regardless of how many jobs finished. |
| Four shards per browser with separate Playwright commands | [One directory and check per browser](INTEGRATION.md#browser-families-that-share-a-config). |
| Numbered jobs plus a separate setup ZIP | The numbered total and [required companion names](INTEGRATION.md#setup-and-other-unsharded-reports). |
| Jobs split by filename, project or filter without `--shard` | A [named suite plan](NAMED-SUITES.md) with expected ZIP names and source files. Add IDs when filters select different tests in the same file. |
| All slots arrived but a test might never have been selected | A [test inventory](INVENTORY.md) from independent discovery with `--list`. |
| Artifacts may come from another run or rerun | [Pin the producing run](INTEGRATION.md#use-metadata-already-in-the-zip) and [identify the attempt](INTEGRATION.md#detect-stale-reports). |
| Only HTML, JSON, JUnit or CTRF files are available | [Add blob output alongside the existing reporter](INTEGRATION.md#preserve-existing-reports) on the next run. |

## A check failed. What now?

1. **Check inputs first.** CLI exit 2 or an Action input error means the checker could not complete. Inspect the path, expected count and plan. A missing directory differs from an empty one.
2. **Look at the specific reports.** For [missing, duplicate or malformed ZIPs](INTEGRATION.md#partial-reports), compare the producer jobs with the artifact download. Keep original ZIPs. Retry with a fresh, flat directory.
3. **Check the selection.** If the inventory differs, [look up an example test ID](INVENTORY.md#3-interpret-a-mismatch) in the same checkout. A test can be missing because of a filter, a failed setup or an interrupted job.
4. **Check native merge separately.** Even complete reports can need a [shared test directory](INTEGRATION.md#different-test-roots-on-windows-and-linux). Keep producer failures visible and label any incomplete diagnostic report as partial.

## Reference and evidence

- [Report format and limits](FORMAT.md) and [safe operation](../SECURITY.md)
- [Downloads and verification](PRERELEASE.md) and [changelog](../CHANGELOG.md)
- [rc.17 trials on 12 additional GitHub projects](evidence/ADOPTION-17.md)
- [Hosted and local validation](VALIDATION.md) and [rc.16 trials on 11 GitHub projects](evidence/ADOPTION-16.md)
- [What to recheck after upgrading Playwright or GitHub Actions](evidence/INTEGRATION-REVIEW.md)
- [Contributing](../CONTRIBUTING.md) and [reporting a problem](https://github.com/Pixel-k/playwright-shard-check/issues/new?template=validation.md)
