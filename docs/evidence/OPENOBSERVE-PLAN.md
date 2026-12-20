# Checking named suites in OpenObserve

[OpenObserve run 50554137826](https://github.com/openobserve/openobserve/actions/runs/50554137826) produced **19 unsharded reports covering 259 spec files**. Every report used the same GitHub run ID, config file and Chromium project. The independent [regression matrix](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/tests/ui-testing/ci-matrix/ci_matrix_regression.json) gives each suite a distinct list of files. That list lets us check which report reached which suite.

## Full attempts only

The [matrix job](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L169-L202) passes the full matrix for this run. The [producer](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L321-L381) runs the files under `playwright-tests/`. Each top-level `onProject` suite records `location.file` relative to that root, so the expected string is `actual_folder/run_files[i]`. All 259 source paths matched exactly.

For this example use a fresh checkout of the producer revision and a full attempt. Preserve the [workflow's skip and cancellation conditions](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L397-L436). Retrying only failed jobs can run a subset of suites and narrow each suite to files with failures. The producer can also fall back to its full selection. For a filtered attempt, supply a separate plan for the intended jobs and their final selected files, or run all jobs together. A full matrix would falsely flag intentionally omitted files. Never infer a retry plan from the reports that arrived.

## Preserve suite identities before flattening

Replace the original download step for a full attempt. Keep one directory per artifact. The inner ZIP names alone do not establish the suite. This example assumes the checker and the Python helper below are available at the repository root. The [pinned workflow](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L430-L436) uses download-artifact v4. Pin the action to a reviewed commit for deployment.

~~~yaml
- uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
  with:
    path: downloads
    pattern: blob-report-*-${{ github.run_attempt }}
    merge-multiple: false
- name: Check the expected suites before native merge
  shell: bash
  run: |
    python openobserve_stage.py "$GITHUB_RUN_ATTEMPT"
    python playwright-shard-check.pyz tests/ui-testing/all-blob-reports \
      --suite-plan suite-plan.json --github-run "$GITHUB_RUN_ID" \
      --expect-config ../playwright.config.js
~~~

Save the helper as `openobserve_stage.py`. It writes the plan before reading the downloads. Each folder such as `blob-report-Reports-Regression-1` supplies exactly one ZIP, copied byte-for-byte to `Reports-Regression.zip`. An absent upload leaves a missing ZIP for the checker. The helper fails on a wrong attempt, an unexpected artifact, an empty directory or ambiguous contents. Use a fresh workspace for each run.

~~~python
"""Stage a full OpenObserve regression run. Invoke at the repository root."""

import json
import re
import shutil
import sys
from pathlib import Path

attempt = sys.argv[1]
if not re.fullmatch("[1-9][0-9]*", attempt):
    raise SystemExit("Expected a positive run attempt")

matrix = Path("tests/ui-testing/ci-matrix/ci_matrix_regression.json")
plan = {}
seen = set()
for row in json.loads(matrix.read_bytes()):
    name = row["testfolder"]
    if not re.fullmatch("[A-Za-z0-9-]+", name) or name.casefold() in seen:
        raise SystemExit("Invalid or repeated suite name")
    seen.add(name.casefold())
    plan[name + ".zip"] = sorted(row["actual_folder"] + "/" + f for f in row["run_files"])

with Path("suite-plan.json").open("x", encoding="utf-8") as stream:
    json.dump({"version": 1, "suites": plan}, stream, indent=2)
    stream.write("\n")

expected = {f"blob-report-{name[:-4]}-{attempt}": name for name in plan}
output = Path("tests/ui-testing/all-blob-reports")
output.mkdir()
for folder in Path("downloads").iterdir():
    if folder.name not in expected or folder.is_symlink() or not folder.is_dir():
        raise SystemExit("Unexpected artifact or wrong attempt")
    items = list(folder.iterdir())
    if (
        len(items) != 1
        or items[0].suffix != ".zip"
        or items[0].is_symlink()
        or not items[0].is_file()
    ):
        raise SystemExit("Expected one regular ZIP per artifact")
    with (
        items[0].open("rb") as source,
        (output / expected[folder.name]).open("xb") as dest,
    ):
        shutil.copyfileobj(source, dest)
~~~

After a successful check, keep the existing [native merge and output checks](https://github.com/openobserve/openobserve/blob/2b23045bfdcc854074d4bea5ebe38355d9f92793/.github/workflows/playwright_bugfix_regression.yml#L477-L501). Retain the producer job results. A matching file set does not prove that every intended test inside each file ran, and exchanging suites with identical file sets would require another identity signal.

## Observations from the published reports

We verified all [20 artifact digests](CI-ARTIFACTS-12.txt) against GitHub. We replayed the original Playwright 1.55.1 HTML and JSON merge command on Windows and Ubuntu under WSL with Node 24.24.0. All six merges on each platform exited zero. The intact renamed set matched every published statistic and all 674 spec ID and outcome pairs. The other cases used local copies.

| Input | Expected / skipped | Original pairs missing | File plan discrepancy |
| --- | ---: | ---: | --- |
| All 19 original ZIPs | 643 / 31 | 0 | None |
| Omit all-skipped OnlineEvals | 643 / 12 | 19 | Missing ZIP |
| Copy DataSources over Reports | 643 / 31 | 3 | Wrong files in Reports |
| Exchange Reports and DataSources | 643 / 31 | 0 | Both assignments wrong |
| Exchange Logs Core and Logs Results | 643 / 31 | 0 | Both assignments wrong, even though each lists 26 files under the same directory |
| Add a second copy of Reports | 646 / 31 | 0 | Unexpected ZIP |

Both reciprocal swaps preserved every published statistic and all ID and outcome pairs. This demonstrates a difference between overall test coverage and correct suite assignment. The OpenObserve workflow did not run this checker upstream.
