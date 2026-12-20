# Same-slot project swaps on Windows and Linux

The [kind-ui/agent-ui run](https://github.com/kind-ui/agent-ui/actions/runs/50536748514) produced 18 blob ZIPs across six separately numbered groups. Its [matrix](https://github.com/kind-ui/agent-ui/blob/72b5d93d15e9361b184982d125b2cfee65bf24da/.github/workflows/ci.yml#L150-L188) passes project filters to Playwright. A [single report job](https://github.com/kind-ui/agent-ui/blob/72b5d93d15e9361b184982d125b2cfee65bf24da/.github/workflows/ci.yml#L198-L215) combines the groups. The [rc.16 trial](ADOPTION-16.md#when-a-same-slot-swap-passes) found that swapping React Strict into React retained 1,410 distinct IDs even though 695 changed.

## Derive the allowed projects

We used the two React filters directly. For the other four groups the producer passes `*` and selects the layer separately. We derived narrower check patterns from its [project definitions](https://github.com/kind-ui/agent-ui/blob/72b5d93d15e9361b184982d125b2cfee65bf24da/playwright.config.mjs#L75-L115). A literal `*` by itself cannot distinguish layers.

| Group | Slots | Allowed project names |
| --- | ---: | --- |
| React | 2 | `wave-*-react` |
| React Strict | 2 | `wave-*-react-strict` |
| Web | 2 | `wave-*-web`, `root-web` |
| Solid | 4 | `wave-*-solid`, `root-solid` |
| Svelte | 4 | `wave-*-svelte`, `root-svelte` |
| Vue | 4 | `wave-*-vue`, `root-vue` |

Playwright [records project names](https://github.com/microsoft/playwright/blob/v1.66.0/packages/playwright/src/reporters/teleEmitter.ts#L189-L198) in each blob. In this run React slot 1 declared waves 1–3 and slot 2 declared waves 3–6. Requiring the same set in every ZIP would reject valid shards. Every project declaring tests must match at least one supplied pattern. Use the exact casing in the config. Only `*` is a wildcard. [Playwright's own filter](https://github.com/microsoft/playwright/blob/v1.66.0/packages/playwright/src/runner/projectUtils.ts#L32-L58) is case-insensitive.

## Replay and results

Stage each group in its own fresh directory by exact layer and numeric slot. A broad `react-*` selector also includes `react-strict-*`. For example, from the source checkout with all four original Vue ZIPs in `vue-reports`, run the following check.

~~~sh
python src/shardcheck.py vue-reports --total 4 --github-run 50536748514 --expect-config ../../playwright.config.mjs --expect-project 'wave-*-vue' --expect-project 'root-vue'
~~~

For each group, replace one ZIP at a time with the corresponding slot from either other group of the same width. Preserve the destination filename. Repeat with and without the project filters, retaining the GitHub run ID and config path. The tests used the CLI and the composite Action's Bash step locally on Windows and Ubuntu WSL. They used real report data and controlled substitutions. No upstream code ran.

| Cases per platform and interface | CLI exit | Action in warning mode |
| --- | --- | --- |
| 6 intact groups with project checks | 0 | `complete=true`, `issue-count=0` |
| 36 substitutions without project checks | 0 | `complete=true`, `issue-count=0` |
| 36 substitutions with project checks | 1 | `complete=false`, `issue-count=2` |

Every protected swap produced a project mismatch and one missing slot because the rejected ZIP could no longer fill its slot. No intact group failed.

**Limits.** Include shared setup and teardown projects where applicable. Empty shards carry no project identity. A project filter cannot enforce the presence of all allowed projects or distinguish two jobs using the same names. Use [independent discovery](../INVENTORY.md) to catch missing tests and a [producer key](../INTEGRATION.md#detect-stale-reports) for otherwise indistinguishable jobs.
