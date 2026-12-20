# rc.17 adoption trials on 12 GitHub projects

**71 real blob ZIPs from 10 projects, plus two job-history replays.** On Windows and Ubuntu WSL, we tested the [rc.17 CLI](../PRERELEASE.md) against original GitHub Actions reports. The tested CLI and Action bundle matched the published downloads byte for byte. We verified artifact digests before reading the ZIPs. We staged controlled substitutions locally. We did not run third-party application code, alter upstream workflows or measure adoption by maintainers.

## Four similar-looking jobs can represent four different plans

Use the number after the slash in each `--shard` command. Keep separate projects in separate folders when they each repeat the same slot numbering. One job with `--shard=1/1` is a numbered group. A job without `--shard` needs [a named plan](../NAMED-SUITES.md) if it is checked on its own.

| Workflow and run | Planned project slots | Same-slot substitutions |
|---|---|---:|
| [microsoft/aspire.dev](https://github.com/microsoft/aspire.dev/blob/69bb285b937c7f34635ecf99dc3f51853be4ea16/.github/workflows/frontend-build.yml#L396-L518) · [run](https://github.com/microsoft/aspire.dev/actions/runs/50542522911) | desktop-chromium, tablet-chromium, mobile-chromium with two each | 12 |
| [brew-lab/thaumic-cast](https://github.com/brew-lab/thaumic-cast/blob/0da3e99a88f348833649c9462c3f2ff63ea6b3c4/.github/workflows/ci.yml#L164-L248) · [run](https://github.com/brew-lab/thaumic-cast/actions/runs/50583022209) | chromium, webkit with four each | 8 |
| [logicplanes/kaeso](https://github.com/logicplanes/kaeso/blob/c1055cb27c89f34527a4ed401892e83c7fa2bc65/.github/workflows/ci.yml#L1371-L1421) · [run](https://github.com/logicplanes/kaeso/actions/runs/50578784766) | Showcase only. chromium and a11y with five each, webkit with one | 10 |
| [Releaseworthy/agentic-qa](https://github.com/Releaseworthy/agentic-qa/blob/9c7d19139030bd4a25292f7af4ab7ee7b2686c13/.github/workflows/ci.yml#L156-L191) · [run](https://github.com/Releaseworthy/agentic-qa/actions/runs/50463414346) | chromium with two, api, firefox and webkit with one each | 6 |
| [sanity-io/sanity](https://github.com/sanity-io/sanity/blob/745750b5a7f984a2bc9b5abf70d27af417051920/.github/workflows/e2e.yml#L205-L213) · [run](https://github.com/sanity-io/sanity/actions/runs/50328980606) | three browser projects with eight slots each | 48 |

For each equal-width pair, we substituted the other project's report in one slot, in both directions, one slot at a time. All **15 intact groups** passed. All **84 swaps** passed the GitHub run and config checks alone. Adding `--expect-project` rejected all 84 on each OS. The first four projects also passed the same controls via the packaged Action's Bash step. Sanity used the CLI. A preliminary Windows assertion about diagnostic wording stopped one trial after the expected rejection. A full repeat and separate in-process verification passed. The initial wording was not recorded.

- **Agentic QA** labels uploads with a global zero-based index. Combining all five ZIPs under `--total 5` rejected all of them. [Use four checks](../ACTION.md#dynamic-matrices-and-project-names) for the four project selections.
- **Sanity** [uploads additional results](https://github.com/sanity-io/sanity/blob/745750b5a7f984a2bc9b5abf70d27af417051920/.github/workflows/e2e.yml#L279-L286). Stage only each browser's ZIPs before the [combined merge](https://github.com/sanity-io/sanity/blob/745750b5a7f984a2bc9b5abf70d27af417051920/.github/workflows/e2e.yml#L388-L404). The uploads omit the attempt number, so the job history alone cannot prove which attempt produced a ZIP.
- **Kaeso** has a [failure-only merge](https://github.com/logicplanes/kaeso/blob/c1055cb27c89f34527a4ed401892e83c7fa2bc65/.github/workflows/ci.yml#L1409-L1440) and short artifact retention. Check immediately after download. Our local replay used a successful producer set.

## Named jobs and generated test titles

We reconstructed project names, selectors, file paths, setup dependencies and test titles from pinned sources with local no-op tests and Playwright 1.66.1. We ran `--discover` per job, then used repeated `--suite-plan` arguments against the original reports. This exercises the new workflow without running upstream application code.

| Run | Matrix | ZIPs | Findings |
| --- | --- | ---: | --- |
| [canonical/microcloud-cluster-manager](https://github.com/canonical/microcloud-cluster-manager/actions/runs/50579639645) | [workflow](https://github.com/canonical/microcloud-cluster-manager/blob/0c0dd5b3f3dd0f86ed278040193e9ef87c3e26b4/.github/workflows/pr.yaml#L257) | 2 | Exact 56 IDs. Run in ui/ and include setup-chromium or setup-firefox. |
| [JorisJonkers-dev/auth-ui](https://github.com/JorisJonkers-dev/auth-ui/actions/runs/50418896080) | [workflow](https://github.com/JorisJonkers-dev/auth-ui/blob/5d0e86363fb95598dfb394fe9565eae942045759/.github/workflows/ci.yml#L87) | 3 | Exact 48 IDs. This failed run still had a complete report set. |
| [ADJ189/Session-clock](https://github.com/ADJ189/Session-clock/actions/runs/50477889001) | [workflow](https://github.com/ADJ189/Session-clock/blob/af166cbc99263dfe67888beecfde07e14241f607/.github/workflows/e2e.yml#L42) | 5 | Project and file match. Static reconstruction missed generated titles in three jobs. Preserve mobile and smoke filters. |
| [SalmaBchir/test_automation_project](https://github.com/SalmaBchir/test_automation_project/actions/runs/50463223176) | [workflow](https://github.com/SalmaBchir/test_automation_project/blob/367151f6c8637b6d5cf3b543eb0dc246f86f6175/.github/workflows/playwright-nightly.yml#L25) | 4 | Project and file match. Static reconstruction missed parameterized titles. Follow the reusable playwright.yml, run inside playwright/ and check API separately from the three browsers. |
| [EternalProg/Test-automation](https://github.com/EternalProg/Test-automation/actions/runs/50459619986) | [workflow](https://github.com/EternalProg/Test-automation/blob/f64cd2d3e20303bd94a1b73810a962022685537d/.github/workflows/nightly.yml#L21) | 3 | Exact 153 IDs across three reports, including repeated setup. Preserve the custom nightly config and shared setup. Parameterized titles use product names and names from JSON. |

For eight ZIPs we matched **257 planned ID entries** including repeated setup across reports. The other nine matched files and projects only. Static reconstruction missed generated titles, so we could not verify their full ID sets. Swapping two ZIPs and removing one were rejected in each of the five sets at the stated level. In a trusted project, [list the actual tests](../INVENTORY.md#one-command-discovery) in the producer directory with the same config, inputs and filters. Avoid parsing titles from source.

## Partial reruns and dynamic matrices

We adapted producer display names in real GitHub job histories to the [staging example](../RERUNS.md). The per-attempt directories in these two tests contained synthetic files.

- [GMX](https://github.com/gmx-io/gmx-interface/actions/runs/49603941006) had three jobs. Both platforms selected attempts 1, 2 and 1. Withholding the replacement for slot 2 left a gap. The original artifacts had expired. [Fixed upload names with overwrite](https://github.com/gmx-io/gmx-interface/blob/baaeb14d01fa700de0550928d34f831b9cc1a113/.github/workflows/release-regression.yml#L190-L204) would need to change before adopting the helper.
- [Alook](https://github.com/alookai/alook/actions/runs/50582735826) returned 120 job records on two pages. All 20 [UI jobs](https://github.com/alookai/alook/blob/73400c849ca845ea342d7368ceae009e69221ad2/.github/workflows/ci.yml#L1621-L1634) carried forward from attempt 1. Dropping page 2 failed staging. One [sample artifact](https://github.com/alookai/alook/actions/runs/50582735826/artifacts/17348865371) held two unsharded stack ZIPs and a manifest. Keep the [existing stack verifier](https://github.com/alookai/alook/blob/73400c849ca845ea342d7368ceae009e69221ad2/.github/workflows/ci.yml#L2249-L2281). Treating the 20 matrix jobs as 20 native shards would be incorrect.
