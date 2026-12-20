# Which report did the merge receive?

We checked **33 additional artifacts from nine runs across four repositories** on Windows and Ubuntu under WSL. [Artifact IDs and digests](CI-ARTIFACTS-11.txt) include 28 producer artifacts and five published merged reports. Every digest matched its GitHub run page. A cancelled run supplied an incomplete set. Other omissions, duplicates, substitutions and stale selections were controlled local experiments. The nine runs and [seven earlier runs](CI-TRIALS.md) together span 68 artifacts and nine projects.

## What each trial changed

| Workflow | What survived a bad merge | Recommended check |
| --- | --- | --- |
| [Home Assistant frontend](HOME-ASSISTANT-COOLIFY.md#home-assistant-frontend) | Swapping gallery slot 2 for app slot 2 lost 70 app IDs but preserved all four slot numbers and the GitHub run ID. | Require the recorded config per family. Use `--total 4 --expect-config playwright.app.config.ts` in the flat app folder. |
| [Coolify](HOME-ASSISTANT-COOLIFY.md#coolify) | An entirely different run of the same PR had all 58 IDs and concealed the flaky outcome. | Require the intended GitHub run ID on the single shard. |
| [Baserow](BASEROW.md) | Replacing slot 3 with slot 2 dropped 101 original IDs while raising the merged HTML count from 411 to 415 distinct IDs. | Check the four slots before merge. Supply the effective total explicitly. |
| [Actual Budget](ACTUAL-BUDGET.md) | A duplicate preserved 245 unique HTML IDs and 245 expected outcomes but lost 82 original ID and outcome pairs. The cancelled run had only slot 1. | Require three slots. Keep the existing cancellation condition. |

## What ran

We used the pinned upstream workflows for artifact selection, directory layout, Playwright versions and native merge settings. The project notes link to the exact revisions and describe any local substitutions. Each intact native merge with a published reference matched its upstream statistics. Home Assistant required separate flat folders per family before the existing staging step. We preserved the original blob contents.

The packaged CLI and Action adapter each passed **48 comparisons per OS**. These comprised the original 20, seven Home Assistant cases, seven Coolify cases, six Baserow cases, seven Actual Budget cases and one additional Gutenberg case with both pins. The Gutenberg setup ZIP has a different config and correctly remained outside the numbered config check. Windows invoked the Action Python entry point for this matrix. Linux invoked the Action shell block. Both systems also ran the Bash pilot described in [validation](../VALIDATION.md).

The actual producers ran on GitHub. Our replays ran locally. The upstream projects have neither installed the checker as part of this trial nor endorsed it. Artifact downloads can expire. Follow the [download method](CI-TRIALS.md#rc10-validation) with the recorded IDs and verify digests before inspecting or merging trusted reports.

## Additional negative controls

On Windows we rebuilt copies of a Playwright 1.66.1 fixture. A second JSONL member raised the native expected count from 10 to 15 while leaving the original stream untouched. A nested non-report JSONL resource made native merge fail. An extra declaration raised the skipped count from 12 to 13. rc.10 accepted all three controls with inventory. rc.11 rejects extra JSONL streams in either mode, and rejects duplicate v2 declarations and unknown explicit format versions in strict mode. Retrying a declared test remains valid.
