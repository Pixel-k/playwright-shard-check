# Dynamic sharding and partial reruns

Use the [simple workflow](examples/playwright.yml) when the whole matrix reruns together. Choose the [partial rerun example](examples/reruns.yml) when a new attempt should reuse reports from jobs that did not run again. It supports one numbered matrix per run.

## Install

1. Copy [reruns.yml](examples/reruns.yml) to `.github/workflows/reruns.yml` and [stage-reruns.py](examples/stage-reruns.py) to `.github/scripts/stage-reruns.py`. The workflow assumes a trusted checkout, an npm lockfile and a local Playwright installation. It passes the same complete index array to the producer matrix and the rc.17 Action.
2. Adapt the test command. If you use custom reporters, [preserve them](INTEGRATION.md#preserve-existing-reports). Keep test jobs required. Every scheduled shard must upload one ZIP even on test failure.
3. After the workflow reaches the default branch, [run it manually](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) with two shards. Inspect the staging log and HTML label. Try rerunning just one producer, then try a new run with zero planned jobs.

The staging helper is optional. The checker itself needs no token. The example grants the merge job `actions: read` so the [GitHub CLI](https://cli.github.com/manual/gh_api) can read job history and the [download action](https://github.com/actions/download-artifact) can retrieve all matching artifacts from this run. The job downloads all matching versions into separate directories.

## Use an existing planner

A [real eShop planner](https://github.com/rrodriguez25/eshop-playwright-tests/blob/1088bda4266c28e8bf8208802738096df24e78d0/.github/workflows/scoped-tests.yml#L120-L140) can schedule zero, one or two shards. Replace the example's manual count with the value your planner uses to launch jobs. Keep the same plan for all attempts of one run.

| Count | Producer matrix | Merge job |
| --- | --- | --- |
| 0 | Skip before expansion | Skip the check and merge |
| 1 | `[1]` and `--shard=1/1` | Check one expected slot |
| 2 to 256 | `[1, 2, …, N]` | Use the count for staging and the full array or count for validation |

[GitHub checks the job condition before expanding the matrix](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idif). A planned zero differs from scheduling four jobs and receiving no reports. The latter is an incomplete run. The 256 limit comes from [GitHub's matrix size](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idstrategymatrix).

## Migrate a workflow that overwrites artifacts

If your [upload uses a fixed per-slot name](https://github.com/gmx-io/gmx-interface/blob/baaeb14d01fa700de0550928d34f831b9cc1a113/.github/workflows/release-regression.yml#L196-L204), change the producer first. Give each upload a new artifact name such as `blob-report-2-attempt-3` and remove `overwrite: true`. Keep the ZIP inside it named `report-2.zip`. A failed retry can leave the prior upload intact. The helper needs distinct artifact names to tell them apart. Use a fresh run after migrating.

## How reports are selected

[GitHub reruns](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs) can preserve successful jobs while repeating failed jobs and their dependents. The [run ID stays fixed](https://docs.github.com/en/actions/reference/workflows-and-actions/variables), so `github-run` alone cannot select an attempt.

Suppose two slots ran in attempt 1 and only slot 2 reruns in attempt 2.

| Slot | Available reports | Selection |
| --- | --- | --- |
| 1 | Attempt 1 | Keep attempt 1 |
| 2 | Attempts 1 and 2 | Use attempt 2 |
| 2 if upload fails | Attempt 1 only | Leave slot 2 missing, even if the old ZIP is valid |

The helper reads [jobs from all attempts](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run) with `filter=all`. It expects the array of pages produced by `gh api --paginate --slurp`. It chooses a slot's latest execution **before** looking for uploads.

- Reserve the displayed job name `Playwright tests I / N` for slot I of N. A reusable workflow may prefix a caller name, which requires adapting the matcher. Name each artifact `blob-report-I-attempt-A`. Keep downloads separate with `merge-multiple: false` and use unique internal ZIP filenames.
- GitHub may issue a new job ID for an earlier execution. In observed runs the copy completed before its new record was created. The helper reuses the prior execution only when start time, finish time, runner ID, conclusion and steps match the previous record. This is observed API behavior. GitHub provides no explicit origin field in those records. A copy without corroboration fails staging. An upload attributed to a copied job also fails because that job did not execute again. If the history, width or naming is ambiguous, start a fresh run.
- A missing upload or expired earlier report leaves a gap. Keep warning mode for diagnostic HTML, or remove `warn-only` to block the merge. Never ignore a staging error. Stage to a new directory for each job.
- Keep any `metadata.shardcheckRun` key constant across attempts of one run and family. An attempt-specific key intentionally rejects mixed attempts. A ZIP containing only previously failed tests cannot replace its full slot. Use an [independent inventory](INVENTORY.md) and rerun the full selection for that slot.

## Verification

The [rc.17 hosted trial](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584504865) generated two real Playwright reports and passed the complete index array to the pinned Action. Windows and Ubuntu both published HTML labeled complete, then partial, then complete again. We deliberately withheld the rerun upload for slot 2 on [attempt 2](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584504865/attempts/2). [Attempt 3](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584504865/attempts/3) retained slot 1 from attempt 1 and used slot 2 from attempt 3. The [trial workflow](https://github.com/Pixel-k/playwright-shard-check/blob/a86116b8fc3ddb8c4c28ea404d0e87bb47614bc5/.github/workflows/reruns.yml) used a fixed two-slot plan and browser-free tests. See also [partial reruns and dynamic matrices](evidence/ADOPTION-17.md#partial-reruns-and-dynamic-matrices).

In a [hosted run on Windows and Ubuntu](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50583081850), two producers uploaded in attempt 1. We reran only slot 2. With its upload deliberately withheld in [attempt 2](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50583081850/attempts/2), both platforms kept slot 1 byte for byte and reported one missing slot. [Attempt 3](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50583081850/attempts/3) selected slot 1 from attempt 1 and slot 2 from attempt 3. This exercised the helper and rc.16 Action in a [small test workflow](https://github.com/Pixel-k/playwright-shard-check/blob/8aa130035373a86de6b19d75b4e46bc216758a1e/.github/workflows/test.yml).

[LibreSign's producer](https://github.com/LibreSign/libresign/blob/ed60d85d23b360b5a2d8b1791fb931d769751b3a/.github/workflows/playwright.yml#L82-L151) uses attempt-specific names and [already selects its own reports](https://github.com/LibreCodeCoop/.github/pull/138). We checked two digest-verified ZIPs and job history from [run 50549038070](https://github.com/LibreSign/libresign/actions/runs/50549038070) on Windows and Ubuntu WSL. The original set passed. In a controlled partial rerun, withholding the replacement left slot 2 missing even with its older ZIP available.

We also replayed real Nextcloud server histories with synthetic artifact directories. In [run 50432681885](https://github.com/nextcloud/server/actions/runs/50432681885), [run 50306347511](https://github.com/nextcloud/server/actions/runs/50306347511) and [run 50313151889](https://github.com/nextcloud/server/actions/runs/50313151889), the helper selected the second attempt only for slots 1, 6 and 1 respectively. Each case kept the other seven original executions. Both operating systems agreed. We did not execute or change upstream workflows.
