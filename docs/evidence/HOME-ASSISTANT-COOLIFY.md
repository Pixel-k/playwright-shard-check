# Windows CI replays with Home Assistant and Coolify

Four public GitHub Actions runs supplied 13 Playwright blob artifacts and one upstream JSON/HTML report. We downloaded these through [nightly.link](https://nightly.link/) and verified each outer ZIP against the SHA-256 digest shown on its GitHub run page. We replayed merges locally on Windows with Node 24.24.0 using the installed Playwright CLI matching each Ubuntu producer. We introduced every fault locally. We did not run producer code, change upstream workflows or test on hosted runners.

**rc.11 recheck on both systems.** All three original families passed. `--expect-config playwright.app.config.ts` rejected the gallery-for-app swap even with the same run ID. For Coolify, `--github-run 50321497183` rejected the later clean set when we requested the earlier flaky run. The tables retain the original rc.10 comparisons.

## Home Assistant frontend

[Run 50554159454](https://github.com/home-assistant/frontend/actions/runs/50554159454) produced three independent matrices for [demo](https://github.com/home-assistant/frontend/blob/341ad167ca6eb96ea31961876684c42e9f14b934/.github/workflows/e2e.yaml#L167-L201), [app](https://github.com/home-assistant/frontend/blob/341ad167ca6eb96ea31961876684c42e9f14b934/.github/workflows/e2e.yaml#L219-L255) and [gallery](https://github.com/home-assistant/frontend/blob/341ad167ca6eb96ea31961876684c42e9f14b934/.github/workflows/e2e.yaml#L273-L309). The [merge job](https://github.com/home-assistant/frontend/blob/341ad167ca6eb96ea31961876684c42e9f14b934/.github/workflows/e2e.yaml#L311-L366) tolerates download errors. Its [collector](https://github.com/home-assistant/frontend/blob/341ad167ca6eb96ea31961876684c42e9f14b934/test/e2e/collect-blob-reports.mjs) prefixes filenames to avoid collisions and skips missing suites.

We reproduced those staged names and the [HTML and JSON configuration](https://github.com/home-assistant/frontend/blob/341ad167ca6eb96ea31961876684c42e9f14b934/test/e2e/playwright.merge.config.ts) locally. We used Playwright 1.66.0 with the workflow arguments `merge-reports -c test/e2e/playwright.merge.config.ts test/e2e/reports/blob`. All five merges generated HTML and exited zero. All six JSON stats from the original merge matched the upstream published results, including start time and duration.

| Input | Native expected / skipped | Distinct completed test IDs | rc.10 strict check per family |
| --- | ---: | ---: | --- |
| Ten original ZIPs | 468 / 2 | 470 | Pass |
| Omit app slot 2 | 398 / 2 | 400 | Missing 2 |
| Replace app slot 2 with app slot 1 | 468 / 2 | 400 | Duplicate 1 and missing 2 |
| Replace app slot 2 with gallery slot 2 | 440 / 2 | 400 | Pass |
| Omit the whole demo family | 446 / 0 | 446 | Missing 1 and 2 in an empty demo directory |

Both app and gallery use four slots in the same run. Swapping a slot across those families defeats slot and run checks. With the 278 intact app IDs as a reference inventory the checker rejected the swap, identifying 70 missing IDs. This control measures substitution against a fixed baseline. For a real gate, use independent discovery per suite or set a distinct producer run key per suite.

Validate each family before staging. For the observed filenames, setting `merge-multiple: true` separately on each download produces the flat family directories we checked. Supply `--total 2` for demo and `--total 4` each for app and gallery. A single `--total 10` on the combined folder would be incorrect. Preserve the producer job statuses, and start in warning mode to retain partial debugging reports.

The original reports contain 77,126 unscoped `onStdIO` events, all without test IDs. The app suite alone contributes 62,142 of those lines.

## Coolify

The [matrix](https://github.com/coollabsio/coolify/blob/fdd39a20a94aa724ad97616d576209b703681da8/.github/workflows/e2e.yaml#L28-L41) has one entry. Its [producer](https://github.com/coollabsio/coolify/blob/fdd39a20a94aa724ad97616d576209b703681da8/.github/workflows/e2e.yaml#L116-L134) still passes `--shard=1/1`. The [merge job](https://github.com/coollabsio/coolify/blob/fdd39a20a94aa724ad97616d576209b703681da8/.github/workflows/e2e.yaml#L136-L168) already flattens downloads. We ran Playwright 1.65.1 with `merge-reports --reporter html ./all-blob-reports` from the e2e directory and generated JSON on fresh copies for statistics.

| Input | Native exit | Expected / flaky | rc.10 inventory and uniqueness |
| --- | ---: | ---: | --- |
| [PR 12942](https://github.com/coollabsio/coolify/actions/runs/50505419990) | 0 | 58 / 0 | Pass |
| [PR 12972, later](https://github.com/coollabsio/coolify/actions/runs/50328935691) | 0 | 58 / 0 | Pass |
| [PR 12972, earlier](https://github.com/coollabsio/coolify/actions/runs/50321497183) | 0 | 57 / 1 | Pass |
| Duplicate PR 12942 ZIP | 0 | 116 / 0 | Duplicate 1 |
| PR 12942 plus later PR 12972 ZIP | 0 | 116 / 0 | Mixed runs and duplicate 1 |
| Empty directory | 1 | No report | Missing 1 |

All three workflow files were byte-identical. Each report contained the same 58 IDs as the PR 12942 reference inventory. Selecting the wrong complete set can conceal the flaky result. A slot and inventory check alone cannot detect this. All three producers recorded the corresponding GitHub run URL. A check that pins identity to the intended run is more useful for this single-slot workflow than a slot check alone.
