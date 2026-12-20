"""Time a synthetic warm-directory scan. Never read user reports."""

import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZIP_DEFLATED, ZipFile

from _source import check


def event(name, **params):
    return json.dumps({"method": name, "params": params}) + "\n"


def measure():
    total = 64
    logs = event("onStdIO", type="stdout", data="x" * 200) * 1000
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for slot in range(1, total + 1):
            shard = {"current": slot, "total": total}
            rows = (
                event("onBlobReportMetadata", shard=shard)
                + event("onConfigure", config={"shard": shard})
                + event("onBegin")
                + logs
                + event("onEnd", result={"status": "passed"})
            )
            with ZipFile(folder / f"{slot}.zip", "w", compression=ZIP_DEFLATED) as z:
                z.writestr("report.jsonl", rows)
        for strict in (False, True):
            timings = []
            for _ in range(6):
                start = perf_counter()
                issues = check(folder, total, strict)
                timings.append(perf_counter() - start)
                if issues:
                    raise RuntimeError(issues)
            print(f"strict={strict} median after warmup {median(timings[1:]) * 1000:.1f} ms")


def generate(folder, tests, steps, logs):
    p = folder
    p.mkdir()
    keys = [f"{i:020x}-{i:020x}" for i in range(tests)]
    (p / "plan.json").write_text(json.dumps(dict(version=1, tests=keys)))
    for slot in range(4):
        with ZipFile(p / f"{slot}.zip", "w", ZIP_DEFLATED) as z, z.open("report.jsonl", "w") as f:

            def emit(method, *, stream=f, **params):
                stream.write(
                    (
                        json.dumps(dict(method=method, params=params), separators=(",", ":")) + "\n"
                    ).encode()
                )

            emit("onBlobReportMetadata", version=2, shard=dict(current=slot + 1, total=4))
            emit("onConfigure", config={})
            entries = [dict(testId=k, title="Example") for k in keys[slot::4]]
            emit("onProject", project=dict(suites=[dict(entries=entries)]))
            emit("onBegin")
            for i in range(logs // 4):
                emit("onStdIO", type="stdout", data=f"{i} " + ("x" * 200), isBase64=False)
            for i, k in enumerate(keys[slot::4]):
                rid = f"{i:032x}"
                emit(
                    "onTestBegin",
                    testId=k,
                    result=dict(
                        id=rid, retry=0, workerIndex=0, parallelIndex=0, startTime=1797624951849
                    ),
                )
                for j in range(steps):
                    sid = f"{j:032x}"
                    emit(
                        "onStepBegin",
                        testId=k,
                        resultId=rid,
                        step=dict(
                            id=sid, title="Before Hooks", category="hook", startTime=1797624951860
                        ),
                    )
                    emit("onStepEnd", testId=k, resultId=rid, step=dict(id=sid, duration=j))
                emit(
                    "onTestEnd",
                    test=dict(testId=k, expectedStatus="passed", timeout=30000, annotations=[]),
                    result=dict(id=rid, duration=5, status="passed", errors=[]),
                )
            emit("onEnd", result=dict(status="passed"))


def measure_events():
    """Exercise log-heavy, step-heavy and zero-step test suites separately."""
    with TemporaryDirectory() as tmp:
        for name, tests, steps, logs in [
            ("logs", 0, 0, 32000),
            ("steps", 1000, 12, 0),
            ("cases", 12000, 0, 0),
        ]:
            folder = Path(tmp) / name
            generate(folder, tests, steps, logs)
            plan = folder / "plan.json" if tests else None
            timings = []
            for _ in range(6):
                start = perf_counter()
                issues = check(folder, 4, True, inventory=plan, unique_tests=bool(tests))
                timings.append(perf_counter() - start)
                if issues:
                    raise RuntimeError(issues)
            print(f"{name} median after warmup {median(timings[1:]) * 1000:.1f} ms")


if __name__ == "__main__":
    measure()
    measure_events()
