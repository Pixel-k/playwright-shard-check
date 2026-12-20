# Four public CI workflows and the limits of a shard check

We verified [40 published artifacts from six GitHub Actions runs](CI-ARTIFACTS-12.txt). Twenty artifacts supplied three projects with numbered Playwright shards. Twenty came from an unsharded workflow, included as a negative control. The references below identify the workflows, versions, native merge commands, controlled faults and published results. The producers ran upstream. The checks and native merge replays ran locally on Windows and Ubuntu under WSL.

| Project | What a local substitution concealed | What to check before merge |
| --- | --- | --- |
| [Lichtblick](LICHTBLICK.md) | Replacing desktop slot 2 with slot 1 kept 16 expected outcomes but only eight original IDs. A different run's slot 2 kept all 16 IDs and outcomes. | Check two slots and pin the producing GitHub run. |
| [Element Call](ELEMENT-JUPYTERLAB.md#element-call) | A Widget shard could replace the same Chromium slot with the correct run and config and still lose 41 Chromium IDs. | Use a separate inventory per family. The Widget family has a shared setup dependency, so leave unique ownership off there. |
| [JupyterLab](ELEMENT-JUPYTERLAB.md#jupyterlab) | A Firefox shard replaced a default browser shard. The merged report kept all six summary values and 1,766 distinct HTML IDs while losing 134 original IDs. | Separate the six numbered families. Use an independent inventory per browser or give each family a separate producer key. |
| [OpenObserve](OPENOBSERVE.md) | A named suite could be copied over another while preserving all aggregate statistics. None of the 19 uploads carried shard metadata. | Outside numbered mode. [Named plans](OPENOBSERVE-PLAN.md) are supported from rc.13. Compare named jobs with a separate plan and producer identity. Do not treat the folder count as a shard total. |

## What rc.12 verified

The project tables retain the initial rc.11 comparison. On **each OS** we rechecked the release CLI and the composite Action's Bash block on 74 cases. All 31 expected successes and 43 expected rejections matched, including the Action's completion flag and issue count. The matrix includes the [previous 48 comparisons](CI-TRIALS-11.md), seven Lichtblick cases, ten Element Call cases and nine JupyterLab cases. We separately confirmed that OpenObserve's original, substituted and incomplete layouts all fail as unnumbered reports. They do not count toward the 74.

The inventory controls used original IDs from an intact numbered family to measure substitutions. This does not establish independent test discovery. For a production gate generate an inventory from the intended test plan with [the discovery reporter](../INVENTORY.md). Do not derive the expected inventory or shard count from the directory under review.

The [earlier trials](CI-TRIALS.md) and [second round](CI-TRIALS-11.md) bring the total to 88 public artifacts across 12 projects with numbered families, plus the 20 OpenObserve artifacts. No upstream workflow was edited or asked to install the checker. These controlled comparisons demonstrate failure modes and integration feasibility. They do not establish adoption or an incident in any project.
