"""Replay two pinned Apple Silicon Playwright reports in a temporary directory."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from _source import check

DIGESTS = {
    "blob-1.42.zip": "d8c25108913574c9c4d89762e55721ba30a23eac951ac4b82690feafbfee354a",
    "blob-1.52.zip": "7227d8730fb17dd0691935c9edeecc72b6046faac54598f488249388ebb70918",
}


def probe(source, root):
    reports = root / "reports"
    reports.mkdir()
    target = reports / source.name
    target.write_bytes(source.read_bytes())
    if hashlib.sha256(target.read_bytes()).hexdigest() != DIGESTS[source.name]:
        raise ValueError(f"Unexpected fixture contents for {source.name}")
    with ZipFile(target) as archive:
        lines = archive.read("report.jsonl").splitlines(keepends=True)
    header = json.loads(lines[0])
    print(source.name, header["params"]["userAgent"])
    if not any("missing shard metadata" in issue for issue in check(reports, 1, True)):
        raise RuntimeError("Unsharded original should fail")
    header["params"]["shard"] = {"current": 1, "total": 1}
    lines[0] = json.dumps(header).encode() + b"\n"
    # Derived IDs exercise event handling only. This is not independent discovery.
    ids = [
        row["params"]["testId"] for row in map(json.loads, lines) if row["method"] == "onTestBegin"
    ]
    plan = root / "plan.json"
    plan.write_text(json.dumps({"version": 1, "tests": ids}), encoding="utf-8")
    for remove in (False, True):
        if remove:
            del lines[
                next(i for i, line in enumerate(lines) if json.loads(line)["method"] == "onTestEnd")
            ]
        with ZipFile(source) as original, ZipFile(target, "w", ZIP_DEFLATED) as output:
            for name in original.namelist():
                output.writestr(
                    name, b"".join(lines) if name == "report.jsonl" else original.read(name)
                )
        issues = check(reports, 1, inventory=plan, unique_tests=True)
        if remove:
            if not any("missing onTestEnd" in issue for issue in issues):
                raise RuntimeError(f"Lost result went undetected: {issues}")
        elif issues:
            raise RuntimeError(issues)
    print(f"Verified original, tagged copy ({len(ids)} attempts) and missing result")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="Pinned Playwright tests/assets directory")
    args = parser.parse_args()
    for filename in DIGESTS:
        with TemporaryDirectory() as tmp:
            probe(args.assets / filename, Path(tmp))
