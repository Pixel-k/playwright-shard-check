# Penpot · Three real integration runs

Replacing a correctly numbered shard with one from a previous run of the same PR preserved **392 distinct test IDs and 384 passes**. The merge succeeded. The rc.9 strict and unique inventory checks accepted this local mix. Each report already identified its origin through `config.metadata.ci.buildHref`, which recorded its original GitHub run URL.

**[rc.10 result](CI-TRIALS.md)** — `--strict` now rejects the mixed-run control on Windows and Linux. The table below preserves the rc.9 baseline.

## Evidence and method

We replayed [run 50556199770](https://github.com/penpot/penpot/actions/runs/50556199770), [run 50551171759](https://github.com/penpot/penpot/actions/runs/50551171759) and [run 50534653366](https://github.com/penpot/penpot/actions/runs/50534653366). All three came from [PR 13725](https://github.com/penpot/penpot/pull/13725). We found no missing or mismatched shards in the originals. The faults below were introduced locally. The upstream maintainers did not run this checker.

The three workflow files at their artifact head revisions were byte-identical. The [matrix](https://github.com/penpot/penpot/blob/7ded524ddd78910c8d14b371a4e0f72606389587/.github/workflows/tests-e2e.yml#L165-L169) uses a configurable shard array. The [producers](https://github.com/penpot/penpot/blob/7ded524ddd78910c8d14b371a4e0f72606389587/.github/workflows/tests-e2e.yml#L203-L226) select the default project and derive the denominator from strategy.job-total. For each sampled run the four matching artifacts followed the default layout and every blob header agreed.

We retrieved the 12 published `integration-blob-report-*` artifacts plus each run's published `integration-json-report` using nightly.link. SHA-256 digests of all 15 outer downloads matched GitHub's artifact API metadata. The public workflow retains blobs for three days, so these historical downloads can expire. We inspected the ZIP member names, kept the original four inner ZIP filenames in a flat directory per run, and used clean copies for every native merge.

The [merge job](https://github.com/penpot/penpot/blob/7ded524ddd78910c8d14b371a4e0f72606389587/.github/workflows/tests-e2e.yml#L351-L364) downloads those matching artifacts with merge-multiple. On Windows with Node 24.24.0 and Playwright Test 1.62.1, we ran the installed Playwright CLI directly with `merge-reports --reporter=html,json,list ./all-blob-reports`, `PLAYWRIGHT_JSON_OUTPUT_NAME=report.json` and HTML auto-open disabled. Its version matched the Debian producers. The six statistics, including start time and duration, matched the published upstream JSON for all three intact runs. This replay used the actual artifacts and command arguments. It did not run GitHub's artifact service or Penpot's producer jobs locally.

## Controlled changes to run 50556199770

| Inputs | Native expected / skipped | Distinct IDs | Native exit | rc.9 strict | rc.9 inventory + unique |
| --- | ---: | ---: | ---: | ---: | ---: |
| Originals, each of three runs | 384 / 8 | 392 | 0 | 0 | 0 |
| Remove slot 2 | 289 / 5 | 294 | 0 | 1 | 1 |
| Copy slot 1 over slot 2 | 386 / 6 | 294 | 0 | 1 | 1 |
| Slot 2 from 50551171759 | 384 / 8 | 392 | 0 | 0 | 0 |

The reference inventory was derived from completed IDs in the intact newest run. This comparison tests substitution against a fixed baseline. It cannot independently establish discovery coverage. Only filenames and selection changed in the fault controls. The original ZIP contents were untouched.

## Where a check fits

Place the check after download and before merging. Require Python in the merge container and use `frontend/all-blob-reports` from the checkout root. Pass the size of the selected shard array to `--total`. The [workflow input](https://github.com/penpot/penpot/blob/7ded524ddd78910c8d14b371a4e0f72606389587/.github/workflows/tests-e2e.yml#L38-L53) can override the default, and the merge job has no producer matrix of its own. Derive the size from the same input expression as the producers. The checker’s literal `--workflow` shortcut cannot evaluate it. Keep the test jobs required and preserve partial reports for debugging. A run URL alone cannot distinguish attempts of one run.
