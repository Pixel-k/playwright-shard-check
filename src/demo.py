"""Offline demonstration with synthetic, browser-free Playwright event streams."""

import json
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

TABLE = "{:<15} {:>4}  {:>6}  {:>10}  {}"


def write_report(path, slot, *, lose_result=False):
    shard = {"current": slot, "total": 2}
    tests = [{"testId": f"case-{i}"} for i in range((slot - 1) * 14, slot * 14)]
    events = [
        ("onBlobReportMetadata", {"version": 2, "shard": shard}),
        ("onConfigure", {"config": {"shard": shard}}),
        ("onProject", {"project": {"suites": [{"entries": tests}]}}),
        ("onBegin", {}),
    ]
    for i, test in enumerate(tests):
        result = {"id": f"attempt-{slot}-{i}"}
        events.append(("onTestBegin", {**test, "result": result}))
        if not lose_result or i:
            events.append(("onTestEnd", {"test": test, "result": {**result, "status": "passed"}}))
    events.append(("onEnd", {"result": {"status": "passed"}}))
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "report.jsonl",
            "".join(
                json.dumps({"method": method, "params": params}) + "\n" for method, params in events
            ),
        )


def passing_ids(path):
    """Read the demo's input IDs before the merger can remap duplicates."""
    with ZipFile(path) as archive, archive.open("report.jsonl") as stream:
        for event in map(json.loads, stream):
            if event["method"] == "onTestEnd" and event["params"]["result"]["status"] == "passed":
                yield event["params"]["test"]["testId"]


def demo():
    from shardcheck import check

    print("Can 28 passes hide 14 missing tests?")
    print("Offline demo with synthetic Playwright events\n")
    print(TABLE.format("Reports", "ZIPs", "Passes", "Unique IDs", "Shard check"))
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        first, second = folder / "1.zip", folder / "2.zip"
        write_report(first, 1)
        write_report(second, 2)
        for label, distinct in [("Intact", 28), ("Renamed copy", 14)]:
            if label == "Renamed copy":
                shutil.copyfile(first, second)
            reports = list(folder.glob("*.zip"))
            ids = [key for report in reports for key in passing_ids(report)]
            issues = check(folder, 2)
            print(
                TABLE.format(
                    label, len(reports), len(ids), len(set(ids)), "FAIL" if issues else "PASS"
                )
            )
            if len(ids) != 28 or len(set(ids)) != distinct or bool(issues) != (distinct == 14):
                return 1

        print("\nWe replaced 2.zip with a copy of 1.zip. The numbers inside tell the story.")
        for issue in issues:
            print(f"  {issue}")

        write_report(second, 2, lose_result=True)
        strict = check(folder, 2, strict=True)
        if check(folder, 2) or not any("missing onTestEnd" in issue for issue in strict):
            return 1
        print("\nWith both shards restored and one result removed, headers pass.")
        print(f"  --strict caught {strict[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(demo())
