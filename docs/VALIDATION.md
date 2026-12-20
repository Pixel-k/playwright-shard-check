# Release validation

For current hosted results, see [Windows and Linux runs](https://github.com/Pixel-k/playwright-shard-check/actions/workflows/check.yml). The results below describe local verification unless a specific hosted run is linked. The [candidate workflow](../.github/workflows/check.yml) makes packaging depend on the [upstream artifact pilot](../.github/workflows/pilot.yml).

## rc.17 · Windows and Linux

[Tag build 50584428179](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584428179) passed all 14 jobs on [28af783](https://github.com/Pixel-k/playwright-shard-check/commit/28af783e8318589dda63f8b552194b715254e361) on attempt 1. [Windows x64](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584428179/job/156084788062) and [Ubuntu x64](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584428179/job/156084788009) consumed blobs 17348599949 and 17348099563 plus inventory bundle 17349166576. They verified 57 distinct upstream specs and separate named jobs from one file. All four [downloads](PRERELEASE.md) matched artifact 17348976485 and both independent builds. The extracted Action and standalone CLI passed on both systems after publication.

[Separate Windows and Linux consumers](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50584504897) installed the Action by tag and full commit without checking out the checker. They accepted independent plans and detected the wrong project, an omitted test and a renamed duplicate. See [12 additional workflow trials](evidence/ADOPTION-17.md) for the limits of the evidence.

- The [project matrix trial](evidence/CROSS-MATRIX-17.md) used original reports from six groups, with 36 controlled substitutions per interface and operating system.
- In [four named workflow layouts](evidence/ADOPTION-16.md#named-jobs), we recreated the file selectors and projects with temporary tests. Generated file and project sets matched all 13 upstream reports. We excluded the synthetic IDs from this comparison. The [upstream pilot](../.github/workflows/pilot.yml) separately checks actual Playwright IDs with independent discovery.
- [Three attempts of a GitHub run with rc.16](RERUNS.md#verification) tested replacement uploads and stale fallback. The same helper also ran against LibreSign reports and Nextcloud job histories.

## rc.16 · Hosted and local checks

[Tag build 50581411977](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50581411977), attempt 1, passed all 14 jobs on [6cc00e9](https://github.com/Pixel-k/playwright-shard-check/commit/6cc00e9bb5bd69bf00b53c69e872d46da033933f). [Windows](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50581411977/job/156075396950) and [Ubuntu](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50581411977/job/156075397108) checked the same two upstream blobs (17347568549 and 17348260369) and inventory bundle (17348240334). We verified all four [public files](PRERELEASE.md) against the packaged artifact (17348260534) and independent local builds.

[Two consumer jobs](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50581461724) installed by tag and commit SHA without a checkout. Both accepted the original inventory, identified one excluded ID despite a full set of reports and flagged the renamed duplicate as both a missing and a repeated shard. See [the external project trials](evidence/ADOPTION-16.md) for the limits of structural checks.

The [integration review](evidence/INTEGRATION-REVIEW.md) lists the upstream behavior and the failure cases that matter when upgrading.

The local suite ran 88 tests. Ubuntu on WSL passed all 88. Windows passed 85 and skipped three POSIX checks. The parser matched the reference on 10,000 generated log events on each platform. Playwright 1.44.1, 1.55.0, 1.63.0 and 1.66.1 ran the [real reporter probe](../scripts/compatibility.py) on both platforms. The new checks exercise attachments on a retried test and reject duplicate discovered IDs in both plan formats.

We altered the attachment's test or result ID in a Playwright 1.66.1 report. Strict mode and the native merger rejected both changes. An artificial event moved after its attempt ended failed strict mode even though the merger tolerated it. The default check only reads shard metadata.

The [hosted workflow trial](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50581664872) used the pinned rc.16 Action, four Ubuntu producers, 28 browser-free tests and four merge scenarios each on Windows and Ubuntu. We omitted the browser install and varied only the staging inputs to the example's merge steps. GitHub stored complete HTML for the original set and partial HTML for both a lost shard and a renamed copy. The empty trial left a stale HTML file in the workspace and uploaded nothing. Each combination of OS and trial used a distinct artifact suffix so all eight merge jobs could share a run.

## rc.15 · GitHub-hosted Windows and Linux

[Run 50579051959](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50579051959), attempt 1 on commit [bce94a5](https://github.com/Pixel-k/playwright-shard-check/commit/bce94a54c60bc593fb6130fdc70e90c4c57e36b2), passed all 13 applicable jobs. Packaging runs on a version tag or manual dispatch. Python 3.10 and 3.15 each passed 85 tests on Linux and 82 on Windows with three POSIX skips. Playwright 1.44.1, 1.55.0, 1.63.0 and 1.66.1 passed the Linux probes. Windows passed 1.66.1. The Linux replay covered eight pinned layouts, including only the Copilot job from AFFiNE.

Two producers uploaded reports 17346099964 and 17347265412 and inventory bundle 17346941680. Both [Ubuntu 26.04 x64](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50579051959/job/156068071667) and [Windows Server 2025 x64](https://github.com/Pixel-k/playwright-shard-check/actions/runs/50579051959/job/156068071729) verified 57 distinct upstream specs. Both detected the intentionally excluded test using the inventory. The missing-shard error annotation comes from the deliberate blocking control. The following step checks that it failed as intended.

## rc.15 · Windows and Ubuntu on WSL

The CLI and the Action shell each matched the [141 replay cases](evidence/CI-TRIALS-14.md) per platform after the source move. We repeated the 57-spec pilot, the same-file filtering check and the OpenObserve staging controls. The [native demo](DEMO.md) reproduced 28 passes for both inputs and 14 distinct IDs after the substitution.

We extracted the six-file Action bundle into a separate consumer directory and ran the example's checks locally. Intact reports produced complete HTML. Warning mode preserved partial HTML for both a lost ZIP and a duplicated shard. Blocking mode stopped the duplicate merge. An empty set skipped the merge. We also exercised interpreter fallback and the missing-Python diagnostic. These local checks do not exercise GitHub's artifact service.

## rc.14 · Windows and Linux

The packaged CLI and the Action's shell each matched [141 comparisons per platform](evidence/CI-TRIALS-14.md). Fresh discovery on a single upstream file distinguished two filtered jobs, flagged a one-test omission and caught swapped ZIPs. We reran the 57-spec EventEmitter pilot, five shell controls and twelve adoption comparisons per platform. We also ran 22 Windows inventory checks. The same-file trial confirmed that native merge left a `resources` directory. Freshly staged ZIPs passed the repeat checks in warning and blocking modes.

On each platform the candidate matched rc.13 on 30,001 generated strict reader inputs, including mutations to nested steps and compact attempts. There were 5,659 accepted and 24,342 rejected. The independent log check agreed on 10,000 records. The compatibility probe exercised Playwright 1.55.1 and 1.66.1 with a real retry, a missing test in a retained file, an incorrect source assignment and independent discovery. See [warm performance](evidence/RESEARCH.md#warm-performance-in-rc14).

## rc.13 · Windows and Linux

The packaged CLI and the Action's Bash step each matched [111 cases per OS](evidence/CI-TRIALS-13.md), including four cross-platform producer fixtures. We verified the new artifact hashes and checked the OpenObserve staging helper separately. The local EventEmitter pilot matched all 57 spec IDs and five shell controls on each OS. Twelve additional adoption comparisons passed on each system and 22 inventory comparisons passed on Windows.

We tested 144 generated argument combinations and 16 calls on Lichtblick artifacts per OS against rc.12. No failure became a pass. Of the 144 generated cases, 33 previously accepted calls now return 2. These include mixed help and validation options, ambiguous paths beginning with a dash and repeated path options with different spellings. Use `--option=value` for values beginning with a dash and `--` before a directory beginning with a dash. The [startup measurements](evidence/RESEARCH.md#cli-startup-in-rc13) separate launch time from warm scans.

The offline suite ran 76 tests from clean source extractions. Windows Python 3.10, 3.12, 3.14 and 3.15 passed with three POSIX skips each. Ubuntu Python 3.14 passed all 76 as an unprivileged user. Linux rebuilt both downloads byte for byte. The strict numbered reader matched rc.12 across 20,001 generated inputs per OS. A separate 10,000-record log comparison passed on each system. We generated unsharded retry reports with Playwright 1.55.1 and 1.66.1 and checked both correct and incorrect file assignments on both platforms.

## rc.12 · Windows and Linux

The packaged CLI and the Action's Bash block each matched [74 workflow cases](evidence/CI-TRIALS-12.md) per OS, including 31 expected successes and 43 expected rejections. We checked both output fields. The three OpenObserve layouts were evaluated separately because that workflow has no numbered reports. The local EventEmitter pilot again passed all five shell controls and merged 57 distinct specs on each OS. [Mixed-platform guidance](INTEGRATION.md#different-test-roots-on-windows-and-linux) covers a separate consumer trial with different test roots.

For each OS the strict reader matched rc.11 on 20,001 generated inputs, including 10,000 additional mutations of compact attempt records. There were 3,020 accepted inputs and 16,981 rejections. The separate [JSON comparison](../scripts/verify_logs.py) agreed on 10,000 log records per OS. We reran 12 adoption cases per OS, 22 inventory comparisons and 19 structural checks on Windows and five inventory checks on Linux.

The release test builds both archives, extracts the source, adds unrelated local files and rebuilds from the extracted sources. Both SHA-256 digests must match and the unrelated files must stay out of the package. The [release checklist](../CONTRIBUTING.md#release-checklist) describes the remaining hosted steps.

## rc.11 · Windows and Linux

The packaged CLI and Action adapter agreed on [48 workflow comparisons](evidence/CI-TRIALS-11.md) per OS. We also repeated the 12 earlier adoption cases on each OS, 22 inventory comparisons and 19 structural checks on Windows, and five inventory checks on Ubuntu under WSL. The [reader evaluation](evidence/RESEARCH.md) covers 20,001 additional cases per OS.

We ran the Playwright 1.66.1 compatibility probe and [pilot](../.github/workflows/pilot.yml) locally on both systems using the pinned, unmodified EventEmitter test sources. We supplied local GitHub environment values, used the installed matching CLI and copied artifacts between steps. In each run the two shards passed 30 and 27 tests. The real Bash block passed five checks including the new pins, filtered inventory, warning and blocking controls. A local Linux pipe truncated a JSON merge at 65,536 bytes. Playwright now writes the file directly. The local pilot then read complete files of 81,193 bytes on Linux and 84,219 on Windows, with 57 distinct IDs each. This did not exercise hosted job orchestration or artifact transfer.

## rc.10 · Windows and Linux

We verified [35 published artifacts from five repositories](evidence/CI-TRIALS.md). On each OS, 20 comparisons passed through both the packaged CLI and the Action adapter, including controlled faults. The 12 [earlier comparisons](evidence/ADOPTION.md) passed again. The public slot reader matched rc.9 on 10,001 inputs per OS, including exact rejection messages. The new directory checks are covered separately. This round used Windows and Ubuntu under WSL only.

## rc.9 · Windows and Linux

We replayed [12 additional comparisons](evidence/ADOPTION.md) on Windows and Ubuntu under WSL. The packaged checker agreed across both systems. We also compared 10,001 public reader outcomes against rc.8, including exact error messages. The following Mac fixture and Docker results are historical rc.8 evidence. No Mac tests ran for rc.9.

## Apple Silicon reports and Linux containers

The rc.8 archive passed 52 tests inside both Debian Python 3.12.16 containers, native Linux amd64 and emulated Linux arm64 under Docker Desktop. Both builds matched the Windows archive byte for byte. The tests used the same image index, `python:3.12-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`, with networking disabled during the checks. The host ran Windows on AMD hardware. Neither container runs macOS.

The pinned [Playwright assets](https://github.com/microsoft/playwright/tree/cf55fb55de0fd7bfab5d663892a4676229857f9e/tests/assets) contain two real Apple Silicon reports. Run `python scripts/mac_fixtures.py /path/to/playwright/tests/assets` from this checkout to verify their hashes and reproduce the comparison.

| Source metadata | Original | Copy with a 1/1 shard header | Copy also missing a test ending |
| --- | --- | --- | --- |
| macOS 14.4, Playwright 1.42.1 | Unsharded, rejected | 21 outcomes accepted | Rejected |
| macOS 15.5, Playwright 1.52.0 | Unsharded, rejected | One failed outcome accepted | Rejected |

Both Docker architectures and Windows agreed on all six checks. The comparison inventory came from start events. It exercises the reader and cannot prove independent discovery. The original fixtures are unchanged.

A Windows control with Playwright 1.66.1 and the three Clock ZIPs confirmed that the merger accepted a decomposed Unicode filename, a regular .DS_Store file beside the reports and a valid report whose name starts with `._`. Adding a synthetic invalid `._second.zip` made both tools fail. The checker now suggests a possible macOS sidecar only for an invalid ZIP with that prefix.


## Candidate regression checks

The rc.7 reader matched rc.6 on 10,001 generated inputs on both Windows and WSL. See [performance and validation](evidence/RESEARCH.md#rc7--scan-performance).

The [comparison on Playwright 1.63.0](evidence/COMPARISON.md) covers selection drift, overlapping assignments, valid empty shards and broken reports. The four-version compatibility probe also checks one-shard ownership with retries. The hosted pilot now requests unique IDs on the complete event suite.

The optional inventory was tested against fresh unsharded discovery for the [77 Windows cases](evidence/INVENTORY-WINDOWS.md), [Linux event and unit suites](evidence/INVENTORY-LINUX.md) and [three Playwright versions](evidence/INVENTORY-EDGES.md). The Linux unit subset had one upstream helper failure and all 28 IDs reported. Passing the inventory does not indicate a green test run.

The updated two-shard workflow commands also ran locally with Linux Node on WSL. The complete inventory passed. With EE-004 excluded only from shard 1 the strict check passed and the inventory check returned one missing ID. Confirm that same negative control on all three hosted runners.

This candidate reused the preserved reports from the suites below. The [Clock fault experiment](evidence/RESEARCH.md) and the compatibility probe exercise missing test results. The 77 original test cases are historical producer results, separate from the current report checks.

## Real suite results

| Repository and selection | Distinct passing cases | Evidence |
| --- | ---: | --- |
| Microsoft Playwright · EventEmitter | 57 | [Four Windows shards](evidence/PROJECT-TESTS.md) and two Linux shards |
| Microsoft Playwright Examples · Clock | 3 | [Clock test and substitution results](evidence/PROJECT-TESTS.md) |
| Microsoft FAST · CSR Todo | 7 | [Local Edge run](evidence/BROWSER-PROJECTS.md) |
| Hotwired Turbo · Autofocus | 10 | [Complete file, including the POST-dependent refresh case](evidence/BROWSER-PROJECTS.md#follow-up-with-all-ten-turbo-autofocus-cases) |

These are selected, pinned suites with local configurations. The 77 cases exclude reruns and repeated layouts. Only the source tests were upstream. We introduced missing, duplicated and mixed reports locally.

In the [upstream pilot](../.github/workflows/pilot.yml) we ran the EventEmitter producer commands locally on Ubuntu under WSL 2 using the pinned sparse checkout, the Playwright 1.66.1 npm bundle and Node 24.24.0. The two ZIPs contained 30 and 27 passes. The native Linux merge had 57 distinct spec IDs and no failed, flaky or skipped tests. Windows accepted the same Linux reports with the configured run ID and merged 57 passes. Local copies do not exercise the Actions artifact service.

## Required hosted evidence

1. Put this directory at the root of a dedicated GitHub repository with Actions enabled. A default-branch push starts the main check. For a candidate build, [dispatch the workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) on that branch. A version tag also requires the replay and the upstream pilot.
2. Confirm four offline jobs covering Ubuntu and Windows on Python 3.10 and 3.15. The Playwright compatibility jobs exercise 1.44.1, 1.55.0, 1.63.0 and 1.66.1. Check that the latest pinned version actually ran the eight-layout replay.
3. Confirm both upstream producers uploaded separate ZIPs. Both merge jobs must assert the intact check, intentionally incomplete warning case, blocking rejection and 57 distinct merged spec IDs. The negative control is expected to annotate a failure. The following step must verify the outcome. Re-run all jobs together if recreating artifacts because the pilot pins the attempt.
4. Record the run URL, commit, attempt, actual OS and architecture from each job, artifact IDs and final checksums. Verify the packaged archive matches the candidate build. A successful package job alone does not supply proof of independent adoption.


No release should be labeled stable on this evidence alone.
