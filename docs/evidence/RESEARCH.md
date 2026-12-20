# Can a green merge conceal a missing result?

Windows, 18 December 2026. We tested how the Playwright merger handles absent and misleading inputs and what this checker can add. These controlled examples do not measure incident frequency. [Public reports, other tools and version probes](FIELD-NOTES.md) are separate evidence.

## Which cases justified a check?

| Experiment | Native merger | Checker |
| --- | --- | --- |
| Remove shard 2 | Exit 0 on eight layouts, fewer passes | Missing slot |
| Copy shard 1 over shard 2 | Exit 0 with 24 passes on eight layouts | Duplicate and missing slots |
| Remove the last event, rebuild ZIP | Exit 1 on eight layouts | Strict mode identifies ZIP and missing event |
| Discard the single failing shard | Exit 0, unexpected count falls from 1 to 0 on three Playwright versions | Missing slot |
| Rename 2.zip to 2.ZIP | Exit 0, passes fall from 6 to 3 on 1.66.1 | Lowercase extension required |
| Mix two runs of Microsoft's starter tests | Exit 0, both tests pass | Strict mode detects mixed tags since rc.3. Pin the expected ID for stale sets |

The [eight-repository replay](REPOSITORIES.md) covers 32 sets on 1.66.1. Six workflows use blob collection. Two only supplied shard layouts. The [three-version probe](FIELD-NOTES.md) exercises retry, failure and an empty shard on 1.44.1, 1.55.0 and 1.66.1. Older releases omit shard information in onConfigure. This changed the checker to compare that field only when present.

## Browser example with real tests

We inspected and ran the [unchanged Microsoft starter spec](https://github.com/microsoft/create-playwright/blob/f1c0986c60111ea7be573776ac680ef8158bc69d/assets/example.spec.js) using Playwright 1.66.1, Node 24.24.0 and headless Edge. The two tests visited playwright.dev and checked the title and installation page. All three individual shard invocations passed with traces and screenshots on. The page is live and can change.

To reproduce in a disposable project, inspect the pinned file, save it as example.spec.js and install @playwright/test@1.66.1 and Edge. Use the following playwright.config.js.

```js
module.exports = {
  testMatch: 'example.spec.js', fullyParallel: true, workers: 1,
  reporter: [['blob'], ['list']],
  metadata: {shardcheckRun: process.env.PILOT},
  use: { channel: 'msedge', trace: 'on', screenshot: 'on' }
};
```

Run `npx --no-install playwright test --shard=1/2` and then `--shard=2/2` with PILOT set to A. Save each generated blob immediately as 1.zip and 2.zip in a fresh directory. Make a second copy of that pair and replace its 2.zip with the output of shard 2 under PILOT=B. Run `python src/shardcheck.py DIR --total 2 --run-id A` on both directories before merging. Both native JSON summaries had two expected and zero unexpected results. The checker returned 0 on the A pair and 1 on the mixed pair. This does not establish artifact authenticity.

## Why metadata is the default

On a Windows machine with Python 3.12, `python scripts/benchmark.py` scanned 64 deflated ZIPs containing 1,000 synthetic log events apiece. Median scan times over five warm runs were 12.9 ms for headers and 405.5 ms for strict mode. These local timings exclude startup, creation and downloads. Actual performance depends on event size and hardware. The [reader limits](../FORMAT.md) favor predictable input sizes over accepting very large event records.

## Ubuntu under WSL 2

We ran Python 3.14.4 and Linux Node 24.24.0 on the Ubuntu 26.04.1 distribution. All timing inputs were on its native temporary filesystem. These are machine-specific measurements, not service targets.

| Operation | rc.1 | rc.2 |
| --- | ---: | ---: |
| Read headers, 64 ZIPs | 3.0 ms | 2.1 ms |
| Read strict event sequences, same ZIPs | 226.0 ms | 112.3 ms |
| Playwright 1.66.1 replay, eight pinned workflows | 38.16 s | 27.94 s |

Run `python3 scripts/benchmark.py` in each checkout. We alternated checkout order across three rounds and took the median of the three warm medians. The header runs were 3.3, 2.9, 3.0 ms and 2.1, 2.1, 2.2 ms. Strict runs were 226.0, 226.4, 225.8 ms and 112.3, 112.9, 111.0 ms. The profiler showed a fresh decoder and many small ZIP reads for each event. The updated reader reuses the same duplicate-key and numeric checks while reading bounded lines from a 64 KiB buffer.

Replay timing is one wall-clock run per version using the same cached YAML files. Repeated widths reduce test producer invocations from 41 to 25. The updated replay with `--fresh` took 38.04 s. The two new modes produced byte-identical results, matching the recorded Windows rows after newline normalization. All versions still check each workflow digest. The three-version Linux compatibility probe reproduced the loss of the failing shard in all three versions.

In the Action's Bash step, we exercised good, mixed and warning-only inputs with real browser ZIPs generated on Windows. Ubuntu had only `python3`, which exposed the need for interpreter fallback. An independent Linux check showed a named pipe passed as a workflow file could block waiting for a writer. The CLI now rejects it before reading.

## rc.4 · Missing results inside a complete ZIP

Starting from the three [Clock reports](PROJECT-TESTS.md), we rebuilt slot 2 in a fresh directory and removed selected JSONL events, retaining the original final report status. No upstream code changed.

| Removed from slot 2 | Playwright 1.66.1 native JSON merge | Strict rc.3 | Strict rc.4 |
| --- | --- | --- | --- |
| Nothing | Exit 0, three passes | Pass | Pass |
| Test ending | Exit 0, two passes and one skipped | Pass | Missing test ending |
| Test beginning | Exit 1 | Pass | Orphan step |
| Both test events with step events left in place | Exit 1 | Pass | Orphan step |

To repeat the retry variant, run [compatibility.py](../../scripts/compatibility.py) as described in [the version probe](FIELD-NOTES.md). It now removes only the first `onTestEnd` from the flaky shard in a temporary copy, leaving the retry intact. All three tested Playwright versions produced the expected strict diagnostic. The unmodified retry reports passed.

### Performance

Same-machine comparison under Ubuntu WSL 2 with Python 3.14.4. The reader uses the standard JSON raw decoder and verifies full consumption after trimming only permitted JSON whitespace. Duplicate keys, extra values and nonstandard numeric literals still fail.

| Warm strict scan | rc.3 | rc.4 |
| --- | ---: | ---: |
| 13 real ZIPs | 7.78 ms | 7.49 ms |
| 64 synthetic log-heavy ZIPs | 113.9 ms | 94.3 ms |

The real sample includes four EventEmitter, three Clock, two FAST, two full Turbo and two starter ZIPs. Each timing divided 12 passes by 12. We discarded one warm-up and took the median of seven timings in each of three alternating rounds, then the median across rounds. The synthetic sample used benchmark.py as above. These in-process timings exclude Python startup and downloads. The small difference on real inputs may be within machine variability. Header-only performance was effectively unchanged.

## rc.7 · Scan performance

We targeted 15% less time on the four upstream suites, 20% less on a step-heavy workload and at most a 5% slowdown elsewhere. These targets apply to warm scans. Each cell gives the median in milliseconds from rc.6 to rc.7.

| Input | Windows Python 3.12 | Ubuntu WSL Python 3.14 |
| --- | ---: | ---: |
| Headers, 11 upstream ZIPs | 1.575 → 1.597 | 0.558 → 0.558 |
| Strict, same 11 ZIPs | 9.108 → 7.456 | 7.355 → 5.755 |
| Strict, 32,000 log events | 54.461 → 41.877 | 46.512 → 33.185 |
| Inventory and unique, 1,000 tests with 12 steps each | 67.966 → 45.356 | 54.083 → 32.946 |
| Inventory and unique, 12,000 tests without steps | 85.052 → 86.749 | 68.272 → 69.157 |

We alternated the two readers for 20 measured rounds after warm-up on the same files. We averaged 20 header scans or five strict scans per round on the [four Windows report sets](INVENTORY-WINDOWS.md), and timed one scan per synthetic workload per round. WSL used its native temporary filesystem. Run `python scripts/benchmark.py` to generate the synthetic workloads and take five warm timings for a single checkout. Tiny differences may be noise.

**Including startup**, the packaged CLI took 167.05 → 145.94 ms on Windows and 110.98 → 87.68 ms on WSL for the step-heavy inventory check. A four-ZIP strict EventEmitter check was effectively unchanged at 98.71 → 98.66 ms and 56.25 → 56.21 ms respectively. These are medians of 16 fresh Python processes per version after warm-up. The archives were on the Windows drive. The comparison excludes producer jobs, downloads and native merging.

The upstream reports contained 1,950 step events for 77 tests. The rc.7 reader remembered at most two validated step prefixes per open report and clears them whenever an attempt ends. It still checks the complete JSON payload and rejects duplicate keys. A different layout falls back to the ordinary parser. Short tests without steps pay a small dispatch cost.

We compared public read_slot results against rc.6 for one valid stream and 10,000 seeded mutations of compact events, including invalid UTF-8, whitespace, extra values and malformed identifiers. Both platforms agreed on 1,360 accepts and 8,641 rejections including error messages. These samples complement the regression tests and cannot guarantee equivalence for every possible input.

## rc.8 · Memory at 125,000 test IDs

Run `python3 scripts/benchmark_memory.py` on Linux. For the baseline copy that script into an extracted rc.7 checkout. It creates two synthetic blob v2 shards in a temporary directory. Each measurement uses a fresh process, an independent inventory and unique ownership checking. The first case splits the IDs evenly. The second repeats all IDs on both shards. We used short declarations to keep each project event under the 8 MiB line limit. Large real projects may hit that limit earlier.

| Three-run median, WSL Python 3.14 | rc.7 peak RSS | rc.8 peak RSS | rc.7 → rc.8 seconds |
| --- | ---: | ---: | ---: |
| Clean split | 62,316 KiB | 43,788 KiB | 0.632 → 0.673 |
| Full overlap | 93,152 KiB | 61,064 KiB | 1.329 → 1.295 |

The reader discards unused fields from large compact project records as they decode. Duplicate JSON keys remain errors, including in discarded fields. Overlap tracking marks IDs in the existing inventory and keeps only five sorted examples. Peak memory fell 30% and 34%. The clean split took about 6% longer in this stress test.

In 16 alternating CLI timings per build after warm-up, header-only checks of four EventEmitter ZIPs took 97.88 → 97.40 ms on Windows and 56.31 → 50.57 ms on WSL. Strict took 100.48 → 100.22 ms and 58.71 → 54.28 ms respectively. The step-heavy CLI workload above took 1.5% longer on Windows and 2.1% longer on WSL. Timings include Python startup and exclude downloads.

## rc.9 · Short tests

The prior memory optimization left a slowdown in a suite of short tests. In rc.9 a compact Playwright test event with an exact method and params prefix only needs the inner object decoded. The decoder still validates nested objects and requires the final closing brace. Nonstandard layouts and extra fields use the original decoder.

| Workload | Windows rc.8 → rc.9 | Ubuntu WSL rc.8 → rc.9 |
| --- | ---: | ---: |
| 12,000 tests without steps, warm | 95.29 → 85.68 ms | 73.12 → 63.84 ms |
| 1,000 tests with steps, warm | 49.60 → 48.65 ms | 35.56 → 34.19 ms |
| Four upstream suites, warm strict | 7.89 → 7.89 ms | 5.74 → 5.64 ms |
| Step workload, fresh CLI | 156.28 → 154.70 ms | 88.03 → 82.62 ms |

These are 16 alternating median timings per build on Windows Python 3.12 and WSL Python 3.14 using the rc.7 methodology. Changes under a few percent may be noise. Windows warm header checks varied from 1.66 to 1.70 ms. The speed benefit is clearest on short tests.

We separately timed six fresh Linux CLI processes per release per case on the rc.8 memory workload, reversing the order every round. Generate the inputs in a new empty folder with `python3 /path/to/benchmark_memory.py generate`. Time `python3 /path/to/playwright-shard-check.pyz clean --total 2 --inventory plan.json --unique-tests --json` with /usr/bin/time. Repeat with overlap for the expected exit 1.

| 125,000 IDs | Median elapsed | Median peak RSS |
| --- | ---: | ---: |
| Clean | 0.68 → 0.58 s | 48,682 → 45,208 KiB |
| All overlapping | 1.305 → 1.11 s | 62,536 → 62,542 KiB |

The previous section timed the imported function. These fresh process timings include the interpreter, ZIP application and JSON output. RSS moved by about 3 MiB on clean runs when changing invocation details, including imports and output flags. Treat the measured decrease as workload-specific. In a separate Python import probe the clean case used about 47 MiB instead of 43 MiB. Neither result establishes a universal memory improvement.

## rc.10 · Large reports and test output

Strict scan times in milliseconds, measured locally with matched archive imports. We warmed both versions, alternated their order and took medians over six rounds for the [upstream numbered sets](CI-TRIALS.md) and ten for the log workloads. Each log sample averaged two scans. The large inputs were on the Windows drive for both systems. These timings exclude process startup, download and native merge.

| Workload | Windows Python 3.12.16, rc.9 to rc.10 | Ubuntu WSL Python 3.14.4, rc.9 to rc.10 |
| --- | ---: | ---: |
| Grafana, eight shards | 508.616 to 485.611 | 506.304 to 489.059 |
| Gutenberg, eight shards | 755.527 to 727.589 | 704.566 to 686.886 |
| Playwright 1.66.1, 12,000 generated console lines in a test | 34.264 to 23.926 | 34.267 to 25.310 |
| Synthetic, 32,000 lines outside tests | 44.072 to 44.638 | 34.563 to 35.253 |

The reader caches up to eight validated prefixes per step method for interleaved workers and clears them when any attempt ends. It decodes compact test-scoped log strings directly. The large upstream sets took 2.5 to 4.5% less time and the test-scoped log workload took 26 to 30% less. Unscoped logs took 1.3 to 2.0% longer in this sample. Small differences can vary between runs.

A separate WSL recheck of the earlier 125,000-ID memory result with equal-length absolute import paths measured 47,268 and 47,348 KiB for rc.8 versus 47,084 and 47,244 KiB for rc.9. The earlier increase of roughly 3 MiB did not reproduce under these conditions. This comparison does not establish a general memory improvement.

## rc.11 · Unscoped output

First we repeated the 32,000-line comparison for 36 paired rounds. The rc.10 median was 3.9% slower than rc.9 on both systems. We set a target of reducing rc.10 time by at least 10% on both systems while retaining the strict parser's behavior. We compared multiple dispatch orders and kept separate correctness and timing checks.

The common compact stdout and stderr forms use literal prefixes. The JSON decoder consumes the entire string including escapes, followed by a check of the remaining fields and legal whitespace. Other layouts retain the ordinary parser. The reader avoids copying an entire log or step line to remove trailing whitespace.

| Workload | Windows 3.12.16, rc.10 to rc.11 in ms | Ubuntu WSL 3.14.4, rc.10 to rc.11 in ms |
| --- | ---: | ---: |
| 32,000 generated unscoped lines | 45.872 to 36.487 | 35.383 to 26.055 |
| Home Assistant app, 62,142 unscoped events | 160.291 to 127.489 | 157.645 to 127.129 |
| Home Assistant demo and gallery, 14,984 unscoped events | 47.616 to 40.842 | 70.611 to 63.262 |
| 12,000 generated test-scoped lines | 24.462 to 22.568 | 25.683 to 24.929 |
| Grafana | 498.686 to 492.143 | 501.043 to 500.541 |
| Gutenberg | 770.527 to 763.678 | 687.910 to 677.887 |
| Step-heavy | 48.579 to 48.349 | 34.142 to 33.218 |
| 12,000 short tests with inventory | 87.330 to 89.271 | 64.805 to 64.589 |
| Four small upstream suites, strict | 7.849 to 8.119 | 5.410 to 5.362 |
| Same suites, headers only | 1.707 to 1.726 | 0.564 to 0.595 |

Medians use alternating paired warm scans of the packaged Python modules. The log benchmark used 36 pairs, Grafana and Gutenberg eight, all others 16. Large real inputs were on the Windows drive for both systems. Small fixtures used local temporary storage. Startup, network and merge time are excluded. Run `python scripts/benchmark.py` in each checkout to reproduce the synthetic workload shapes. Large upstream artifacts can expire.

All 36 unscoped pairs and all 16 Home Assistant app pairs favored rc.11 on each system. The app took 20.5% less time on Windows and 19.4% less on Linux. The other two families together improved 14.2% and 10.4%. Small workloads varied. Header-only scans rose by 0.019 and 0.031 ms, with both modes now checking all ZIP member names. The Windows short-test and small-suite scans rose 2.2% and 3.4%. Avoid extrapolating timings to total CI duration.

We used an independent [JSON reference check](../../scripts/verify_logs.py) for 10,000 generated cases, covering escaping, Unicode, tagged and untagged output, control bytes, duplicate fields and malformed endings. The public reader agreed on 6,543 accepted and 3,457 rejected inputs per system. A separate 10,001-case comparison against rc.10 preserved exact outcomes and error messages for the mutated event corpus. Deliberately changed archive and identity rules are tested separately.

## rc.12 · Small workloads and process startup

The first 28-pair recheck of rc.10 and rc.11 reproduced a 1.1% slowdown on the Windows short-test workload. The previous header-only regression did not reproduce consistently. We compared alternative buffering and parsing strategies, then compared the packaged rc.11 and rc.12 modules on the same inputs. A single buffered reader now reads both the header and subsequent events. Directory enumeration also validates that the directory exists. Compact, unannotated test starts and successful endings can skip deserializing their full dictionaries. All such records still go through attempt pairing. Nonmatching layouts use the ordinary decoder.

| Warm scans in milliseconds | Pairs | Windows 3.12.16, rc.11 to rc.12 | Ubuntu WSL 3.14.4, rc.11 to rc.12 |
| --- | ---: | ---: | ---: |
| Four small suites, headers | 28 | 1.780 to 1.663 | 0.693 to 0.638 |
| Four small suites, strict | 28 | 7.963 to 7.275 | 6.852 to 6.027 |
| [Lichtblick](LICHTBLICK.md), 16 tests | 28 | 4.315 to 4.132 | 5.148 to 4.743 |
| 12,000 short tests with inventory | 28 | 85.547 to 66.919 | 72.292 to 51.137 |
| Steps | 14 | 49.827 to 44.421 | 41.021 to 34.586 |
| Unscoped logs | 20 | 38.247 to 37.590 | 31.930 to 31.000 |
| Test-scoped logs | 14 | 29.368 to 31.375 | 24.402 to 23.685 |
| Grafana | 8 | 655.091 to 597.950 | 540.454 to 520.462 |
| Gutenberg | 8 | 951.888 to 902.247 | 734.686 to 688.361 |
| Home Assistant app | 14 | 181.719 to 169.916 | 135.232 to 130.647 |

These are medians after warm-up, alternating scan order. We copied small inputs to local storage for each OS. Large upstream ZIPs remained on the Windows drive. The 12,000-case scan was faster in 27 of 28 Windows pairs and all 28 Linux pairs. The initial Windows test-scoped log result was 6.8% slower. A 48-pair repeat gave 26.337 to 25.854 ms on Windows and 25.177 to 23.676 on Linux. Only 19 of those 48 Windows pairs favored rc.12. We consider that workload inconclusive.

A separate test ran the packaged CLI from a fresh Python process on Lichtblick. Median strict checks went from 116.482 to 118.040 ms on Windows and 45.280 to 46.101 ms on Linux. Header checks went from 112.146 to 111.528 and 40.587 to 41.448 ms respectively. For tiny suites the interpreter and imports dominate. The warm scan gain alone does not imply faster CI.

We compared rc.12 launches with and without Python site initialization over 24 more pairs. The Action entry point took 110.670 to 106.142 ms on Windows and 29.563 to 28.897 ms on Linux. The Action now uses `python -E -S`. The CLI can also run with `python -S` using only the standard library. In that separate trial the same rc.12 CLI took 120.506 to 118.108 ms and 48.072 to 45.846 ms. Local Python installations vary.

## CLI startup in rc.13

We timed complete launches of each packaged CLI with the same Python interpreter, default site initialization and captured output. Each command had one warm-up per build followed by 36 rounds rotating through all six build orders equally. The reports were two local [Lichtblick ZIPs](LICHTBLICK.md) with 16 outcomes. Inputs and CLI were on native storage for each OS. Times include interpreter startup, validation and process exit with warm filesystem caches.

| Median ms | rc.11 | rc.12 | rc.13 | Reduction vs rc.12 | Faster pairs vs rc.12 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows 3.12.16, headers | 113.295 | 115.551 | 112.584 | 2.6% | 27/36 |
| Windows, strict | 118.306 | 118.788 | 114.977 | 3.2% | 29/36 |
| Windows, version | 115.745 | 115.070 | 88.540 | 23.1% | 36/36 |
| Ubuntu WSL 3.14.4, headers | 43.783 | 44.335 | 35.140 | 20.7% | 35/36 |
| Ubuntu, strict | 48.782 | 48.749 | 39.283 | 19.4% | 36/36 |
| Ubuntu, version | 40.801 | 40.745 | 19.942 | 51.1% | 36/36 |

The CLI now uses one exact-option parser and imports the ZIP reader only when needed. On Windows the header comparison against rc.11 was close at 0.711 ms. These local medians do not predict hosted runner latency.

We separately repeated in-process scans with alternating order, dropping a warm-up pair. Positive numbers in the launch table mean shorter waits. The table below reports absolute median times to show small changes in either direction.

| Warm checks in ms | Pairs | Windows rc.12 to rc.13 | Linux rc.12 to rc.13 |
| --- | ---: | ---: | ---: |
| Four small suites, headers | 28 | 1.755 to 1.795 | 0.639 to 0.620 |
| Four small suites, strict | 28 | 8.097 to 8.210 | 5.360 to 5.397 |
| Lichtblick strict | 28 | 4.393 to 4.392 | 4.064 to 4.007 |
| 32,000 log records | 20 | 41.285 to 40.622 | 28.589 to 29.071 |
| 1,000 tests with steps | 14 | 49.769 to 49.439 | 32.824 to 33.580 |
| 12,000 short tests | 28 | 73.189 to 72.793 | 51.509 to 51.173 |

The largest warm slowdown here was Linux step processing, 0.756 ms or 2.3%. Windows small-suite strict scans took an extra 0.113 ms. The launch gains apply to calls from a new interpreter.

## Warm performance in rc.14

We compared the packaged rc.13 and rc.14 readers inside one process per platform. The reader now checks simple log and step events without allocating a second event object. It passes identifiers from compact test attempts directly to the same lifecycle checks used by the full JSON decoder. Escaped strings and unfamiliar formats still use the full decoder. We rejected a separate experiment that buffered whole small ZIPs because it slowed Linux header reads.

### Warm medians in milliseconds

Each entry runs from rc.13 to rc.14. Positive reductions mean faster scans. Wins count paired samples with a shorter time in rc.14. We alternated order, discarded one warm-up pair and ran the same workloads on Windows Python 3.12.16 and Ubuntu under WSL Python 3.14.4. Small inputs were on each OS's own filesystem. Large downloaded reports stayed on the Windows volume. Times exclude process startup and native merging.

| Workload | Windows ms | Reduction | Wins | Linux ms | Reduction | Wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Four small suites, headers | 1.825 to 1.850 | -1.4% | 19/36 | 0.674 to 0.651 | +3.4% | 20/36 |
| Four small suites, strict | 9.299 to 9.153 | +1.6% | 22/36 | 6.019 to 5.659 | +6.0% | 29/36 |
| Lichtblick strict | 4.618 to 4.487 | +2.8% | 62/100 | 4.080 to 4.023 | +1.4% | 62/100 |
| 32,000 log events | 40.834 to 33.348 | +18.3% | 30/30 | 29.849 to 24.526 | +17.8% | 30/30 |
| 1,000 tests with 12 steps each | 47.096 to 39.166 | +16.8% | 30/30 | 33.630 to 23.931 | +28.8% | 30/30 |
| 12,000 short tests | 69.671 to 57.854 | +17.0% | 36/36 | 52.239 to 41.032 | +21.5% | 36/36 |
| Console output | 24.780 to 22.184 | +10.5% | 10/10 | 24.817 to 22.523 | +9.2% | 10/10 |
| Grafana | 539.373 to 531.668 | +1.4% | 10/16 | 502.940 to 491.095 | +2.4% | 13/16 |
| Gutenberg | 783.316 to 767.312 | +2.0% | 6/8 | 692.818 to 678.559 | +2.1% | 6/8 |
| Home Assistant app | 187.485 to 164.518 | +12.3% | 9/10 | 137.202 to 120.649 | +12.1% | 10/10 |
| Home Assistant gallery and demo | 49.638 to 49.514 | +0.3% | 6/10 | 63.875 to 59.940 | +6.2% | 8/10 |
| Four small suites, headers (repeat) | 1.962 to 1.929 | +1.7% | 59/100 | 0.624 to 0.606 | +2.9% | 70/100 |
| Four small suites, strict (repeat) | 8.216 to 7.898 | +3.9% | 69/100 | 5.522 to 5.266 | +4.6% | 79/100 |

The four small workloads combine the upstream event and clock suites and two browser project sets. The initial 36-pair Windows header median rose by 0.025 ms even though 19 pairs were faster. We repeated both four-suite comparisons over 100 more pairs and retained both results. Small differences can change sign under load. The [benchmark script](../../scripts/benchmark.py) reproduces the synthetic workload shapes. [Workflow evidence](CI-TRIALS-14.md) includes the new real reports.

### Fresh CLI processes

We also captured 24 alternating launch pairs per command and OS, after one warm-up. These secondary checks used the two Lichtblick ZIPs for headers and strict mode, captured output and default Python site initialization. The table shows elapsed milliseconds including interpreter startup. These measurements are machine-specific.

| Platform | Headers | Strict | Version |
| --- | ---: | ---: | ---: |
| Windows | 112.069 to 111.374 | 116.166 to 117.709 | 86.968 to 86.611 |
| Linux | 33.804 to 34.091 | 37.665 to 37.957 | 20.723 to 20.766 |

## Implications for adoption

Start with an informational warning on one job family. Compare its warnings with producer status, especially on failed and retried jobs. Only block publishing when the intended retry policy is clear. A team already validating file provenance or test inventory should compare coverage before adding another check. The experiments establish technical utility, not demand for a standalone tool.
