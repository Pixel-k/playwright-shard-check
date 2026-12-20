# Gutenberg can gain 21 passes while losing an entire shard

We replayed the actual reports from [WordPress/gutenberg run 50549229917](https://github.com/WordPress/gutenberg/actions/runs/50549229917) on Ubuntu under WSL. The artifact was intact. In a local copy, replacing slot 2 with slot 1 added 21 passes to the native count while removing 400 original test outcomes. The checker flagged both the duplicate and the missing slot. No upstream code or CI settings were changed.

**[rc.10 result](CI-TRIALS.md)** — `--total 8 --unsharded report.zip` validates all nine files in place when the extra report is required. The table below uses the original numbered-only check.

| Input to the merge job | Native HTML exit | JSON expected / skipped | Distinct spec IDs | Strict check, total 8 |
| --- | ---: | ---: | ---: | --- |
| Original nine ZIPs | 0 | 3,443 / 29 | 2,511 | Rejects unsharded report.zip |
| Eight numbered ZIPs | 0 | 3,220 / 23 | 2,511 | Pass |
| Numbered, slot 2 removed | 0 | 2,822 / 21 | 2,249 | Missing 2 |
| Numbered, slot 1 copied over 2 | 0 | 3,241 / 23 | 2,249 | Duplicate 1, missing 2 |

Every native merge reported zero unexpected or flaky results. The intact numbered set contained 3,243 distinct completed **test** IDs. Native **spec** IDs group cases across projects, so they need not equal the test count. We had no independent discovery manifest. This experiment tests slot coverage and event integrity only.

## Where the check fits

The [workflow at the recorded head](https://github.com/WordPress/gutenberg/blob/4c669783469aebe865e09ddd542769cbb931f502/.github/workflows/end2end-test.yml#L127-L128) sets eight parts. The [numbered uploads](https://github.com/WordPress/gutenberg/blob/4c669783469aebe865e09ddd542769cbb931f502/.github/workflows/end2end-test.yml#L164-L171) use the same prefix as the [RTC](https://github.com/WordPress/gutenberg/blob/4c669783469aebe865e09ddd542769cbb931f502/.github/workflows/end2end-test.yml#L240-L245) and [Site Editor](https://github.com/WordPress/gutenberg/blob/4c669783469aebe865e09ddd542769cbb931f502/.github/workflows/end2end-test.yml#L312-L317) uploads. The [merge job](https://github.com/WordPress/gutenberg/blob/4c669783469aebe865e09ddd542769cbb931f502/.github/workflows/end2end-test.yml#L360-L380) gathers blob-reports--* and deletes individual uploads. Its downloaded artifact contains report-1.zip through report-8.zip and report.zip. The ninth file has no shard metadata. The final artifact cannot establish which optional job supplied it.

Validate the numbered family immediately after download, before the HTML command. Keep the combined directory intact for the original merge. The existing workflow tolerates report failures, so start with a warning. A successful numbered check cannot establish that every optional job is present.

## Reproduce locally

[Public artifact 17335365533](https://api.github.com/repos/WordPress/gutenberg/actions/artifacts/17335365533) was fetched through nightly.link. Its SHA-256 matched the GitHub API digest. Artifacts expire. Use an isolated disposable checkout with a reviewed copy of the checker, no credentials and the workspace dependencies already installed. Review downloaded reports before processing them.

~~~bash
set -eu
curl -fL https://nightly.link/WordPress/gutenberg/actions/artifacts/17335365533.zip -o bundle.zip
echo 'a9cea54d792940f98caa8750e688917dff65009387a49650d1c02b9054aed4a8  bundle.zip' | sha256sum -c -
python3 -m zipfile -e bundle.zip test/e2e/all-blob-reports
mkdir numbered loss duplicate
cp test/e2e/all-blob-reports/report-[0-9]*.zip numbered/
cp numbered/report-{1,3,4,5,6,7,8}.zip loss/
cp numbered/*.zip duplicate/
cp numbered/report-1.zip duplicate/report-2.zip
python3 playwright-shard-check.pyz numbered --total 8 --strict
PLAYWRIGHT_HTML_OPEN=never npm exec --no --workspace @wordpress/e2e-tests-playwright -- playwright merge-reports --reporter html ./all-blob-reports
~~~

Repeat the checker on each directory. To compare HTML results, place a fresh copy of each selection at test/e2e/all-blob-reports in its own workspace. Use the JSON reporter on another fresh copy for counts.

We ran that exact npm workspace merge command with Node 24.24.0, npm 11.6.2 in offline mode, Playwright 1.65.0 matching the producer headers, Python 3.14.4 and checker rc.9. We created a minimal npm workspace with the [original workspace name](https://github.com/WordPress/gutenberg/blob/4c669783469aebe865e09ddd542769cbb931f502/test/e2e/package.json) and directory. Each HTML file was nonempty. The jobs that generated the ZIPs ran upstream. We replayed the download layout and merge locally without running WordPress, invoking hosted Actions or opening the generated HTML.
