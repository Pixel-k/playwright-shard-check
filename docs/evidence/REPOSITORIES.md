# Eight pinned Playwright shard layouts

[Recorded output](results.txt) covers 32 cases on Windows with Playwright 1.66.1, Node 24.24.0 and Python 3.15.2. Each workflow supplied a shard layout. The replay ran 24 local no-op tests per layout using [Playwright sharding and the blob reporter](https://playwright.dev/docs/test-sharding). No upstream scripts, tests, secrets or CI artifacts were used.

## Reading the results

All eight intact sets passed both checks. Native merge exited successfully on all 16 sets with a removed or replaced shard. Removing shard 2 reduced the count as shown below. Copying shard 1 over shard 2 left the count at 24 in every layout. The JSON reporter's `stats.expected` counts expected outcomes, so a repeated test can mask an absent one. Both checker modes detected every removal and replacement.

For the final case the replay removed the last `onEnd` event from shard 2 and rewrote the ZIP. Native merge exited 1 in all eight cases. Strict mode reported the missing event before merge. The default metadata check accepted these archives.

## Workflows with blob collection and merging

The counts below are local test outcomes. They do not estimate actual upstream test losses.

| Pinned workflow | Suite | Shards | Passes without shard 2 | Integration detail |
|---|---|---:|---:|---|
| [supabase/supabase](https://github.com/supabase/supabase/blob/de857509221c2e745da8a7fd540fb484c5ae939b/.github/workflows/studio-e2e-test.yml#L20-L21) | Studio | 2 | 12 | The [run step](https://github.com/supabase/supabase/blob/de857509221c2e745da8a7fd540fb484c5ae939b/.github/workflows/studio-e2e-test.yml#L155-L162) uses weights of 62 and 38. The local suite uses even weights. |
| [plausible/analytics](https://github.com/plausible/analytics/blob/5b515a28f137fd97d8dc7b3f3501f80e95645082/.github/workflows/tracker.yml#L27-L28) | Tracker | 4 | 18 | The [download step](https://github.com/plausible/analytics/blob/5b515a28f137fd97d8dc7b3f3501f80e95645082/.github/workflows/tracker.yml#L66-L75) selects numbered tracker artifacts. Keep this suite separate from other workflows. |
| [nextcloud/server](https://github.com/nextcloud/server/blob/9b6cb1f361d4e2fa68d92926ad52574c5d319a4a/.github/workflows/playwright.yml#L125-L126) | Server | 8 | 21 | Exclude the [setup blob](https://github.com/nextcloud/server/blob/9b6cb1f361d4e2fa68d92926ad52574c5d319a4a/.github/workflows/playwright.yml#L329-L334) before checking. The [download pattern](https://github.com/nextcloud/server/blob/9b6cb1f361d4e2fa68d92926ad52574c5d319a4a/.github/workflows/playwright.yml#L371-L379) includes it. |
| [WordPress/gutenberg](https://github.com/WordPress/gutenberg/blob/50219aa5bfc3d471f888a40748c59add0e657c33/.github/workflows/end2end-test.yml#L127-L128) | Playwright | 8 | 21 | Read `part` and `totalParts`. The [merge pattern](https://github.com/WordPress/gutenberg/blob/50219aa5bfc3d471f888a40748c59add0e657c33/.github/workflows/end2end-test.yml#L360-L379) also selects [RTC](https://github.com/WordPress/gutenberg/blob/50219aa5bfc3d471f888a40748c59add0e657c33/.github/workflows/end2end-test.yml#L240-L245) and [Site Editor](https://github.com/WordPress/gutenberg/blob/50219aa5bfc3d471f888a40748c59add0e657c33/.github/workflows/end2end-test.yml#L312-L317) artifacts. Isolate the numbered parts. |
| [penpot/penpot](https://github.com/penpot/penpot/blob/366d8de68a3d90dc2e0eaa732cdecf43a6224156/.github/workflows/tests-e2e.yml#L159-L168) | Integration | 4 | 18 | Use the fallback array only for the default run. Callers can override it. Pass the [effective job count](https://github.com/penpot/penpot/blob/366d8de68a3d90dc2e0eaa732cdecf43a6224156/.github/workflows/tests-e2e.yml#L203-L224) as `--total`. |
| [element-hq/element-web](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L49-L50) | Chrome | 4 | 18 | Select the non-scheduled count. Scheduled jobs use one runner per project. Separate [projects](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L121-L147) by [artifact name](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L194-L199) before the [combined merge](https://github.com/element-hq/element-web/blob/adb3e4fb7495e504881cae9c4e9d9fc62dc2f42f/.github/workflows/build-and-test.yaml#L337-L350). |

## Additional shard layouts

These two workflows provide test arguments. The selected jobs do not establish a native blob merge. The local replay adds the blob reporter and merge step.

| Pinned workflow | Suite | Shards | Passes without shard 2 | Integration detail |
|---|---|---:|---:|---|
| [documenso/documenso](https://github.com/documenso/documenso/blob/9ffe6f6dddc080e511b3dfac22e9de7f7d1f28b5/.github/workflows/e2e-tests.yml#L42-L59) | UI | 6 | 20 | Read the six explicit UI arguments. The API/license job has no shard number. The [results gate](https://github.com/documenso/documenso/blob/9ffe6f6dddc080e511b3dfac22e9de7f7d1f28b5/.github/workflows/e2e-tests.yml#L93-L111) checks job status. |
| [toeverything/AFFiNE](https://github.com/toeverything/AFFiNE/blob/133be91a5d7131b8a5126e94f2b1ff5278b06bb3/.github/workflows/build-test.yml#L1522-L1526) | Copilot | 5 | 19 | Select just the [Copilot test](https://github.com/toeverything/AFFiNE/blob/133be91a5d7131b8a5126e94f2b1ff5278b06bb3/.github/workflows/build-test.yml#L1553-L1572). The [cloud test](https://github.com/toeverything/AFFiNE/blob/133be91a5d7131b8a5126e94f2b1ff5278b06bb3/.github/workflows/build-test.yml#L1590-L1597) has a different layout. |

## Reproduction

Run from this directory with Python, Node and npm installed.

```sh
npm install --no-save --ignore-scripts @playwright/test@1.66.1
python scripts/replay.py
```

For offline use, supply `--pw PATH` to the installed `@playwright/test` directory and `--cache PATH` to a directory containing the eight linked workflow files under their original basenames. [replay.py](../../scripts/replay.py) checks SHA-256 after converting CRLF to LF. Workflow-specific extraction is limited to the pinned files. It does not extend the checker's `--workflow` support.

By default the replay generates one synthetic blob set per distinct shard count within a single invocation. Each of the 32 cases receives a fresh copy and an independent check and native merge. Use `python scripts/replay.py --fresh` to regenerate every set. The workflow cache stores only YAML inputs. Every digest is checked in both modes.

These are eight examples across five widths, with repeated widths exercising the same synthetic suite. The results test shard accounting. They cannot establish CI failure rates, project compatibility, run identity or actual coverage.
