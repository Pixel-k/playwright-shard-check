"""Measure peak RSS of two large inventory scans in fresh Linux processes."""

import json
import pathlib
import subprocess
import sys
import tempfile
import time
import zipfile


def generate():
    n = 125000
    ids = [f"{i:020x}-{i:020x}" for i in range(n)]
    pathlib.Path("plan.json").write_text(
        json.dumps(dict(version=1, tests=ids), separators=(",", ":"))
    )
    for mode in ["clean", "overlap"]:
        p = pathlib.Path(mode)
        p.mkdir(exist_ok=True)
        for i in range(2):
            with (
                zipfile.ZipFile(p / f"{i}.zip", "w", zipfile.ZIP_DEFLATED) as z,
                z.open("report.jsonl", "w") as out,
            ):

                def emit(m, *, stream=out, **args):
                    stream.write(
                        (
                            json.dumps(dict(method=m, params=args), separators=(",", ":")) + "\n"
                        ).encode()
                    )

                emit("onBlobReportMetadata", version=2, shard=dict(current=i + 1, total=2))
                emit("onConfigure", config={})
                keys = ids if mode == "overlap" else ids[i::2]
                emit(
                    "onProject", project=dict(suites=[dict(entries=[dict(testId=k) for k in keys])])
                )
                emit("onBegin")
                for k in keys:
                    emit("onTestBegin", testId=k, result=dict(id="r"))
                    emit("onTestEnd", test=dict(testId=k), result=dict(id="r", status="passed"))
                emit("onEnd", result=dict(status="passed"))


def measure(mode):
    import resource

    from _source import check

    start = time.perf_counter()
    issues = check(mode, 2, inventory="plan.json", unique_tests=True)
    if mode == "clean" and issues:
        raise RuntimeError(issues)
    if mode == "overlap" and (len(issues) != 1 or "multiple shards (125000)" not in issues[0]):
        raise RuntimeError(issues)
    print(
        mode,
        round(time.perf_counter() - start, 3),
        "s",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "KiB",
    )


if __name__ == "__main__":
    if sys.platform != "linux":
        sys.exit("Run on Linux for peak RSS in KiB")
    if len(sys.argv) == 1:
        with tempfile.TemporaryDirectory() as tmp:
            for task in ("generate", "clean", "overlap"):
                subprocess.run(
                    [sys.executable, str(pathlib.Path(__file__).resolve()), task],
                    cwd=tmp,
                    check=True,
                )
    elif sys.argv[1] == "generate":
        if any(pathlib.Path.cwd().iterdir()):
            raise ValueError("Expected empty benchmark directory")
        generate()
    elif sys.argv[1] in ("clean", "overlap"):
        measure(sys.argv[1])
