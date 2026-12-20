"""Compare strict log handling with Python's JSON reader on generated one-line events."""

import json
import random
from collections import Counter
from io import BytesIO
from zipfile import ZipFile

from _source import read_slot

START = b"""{"method":"onBlobReportMetadata","params":{"shard":{"current":1,"total":1}}}
{"method":"onConfigure","params":{"config":{}}}
{"method":"onBegin"}
"""
END = b'\n{"method":"onEnd","params":{"result":{"status":"passed"}}}'


def distinct(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("repeated field")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(value)


def reference(data):
    try:
        item = json.loads(
            data.decode("utf-8"), object_pairs_hook=distinct, parse_constant=reject_constant
        )
    except ValueError:
        return False
    return (
        isinstance(item, dict)
        and item.get("method") == "onStdIO"
        and isinstance(item.get("params", {}), dict)
    )


def accepted(data):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("report.jsonl", START + data + END)
    stream.seek(0)
    try:
        return read_slot(stream, 1, True) == 1
    except ValueError:
        return False


def samples():
    rng = random.Random(7713)
    identity = {"testId": "a" * 20 + "-" + "b" * 20, "resultId": "c" * 32}
    changes = (
        b"",
        b" ",
        b"\r",
        b"\t",
        b"\x00",
        b"\xff",
        b'"',
        b"\\",
        b"}",
        b'","data":"',
        b"NaN",
        b"{}",
    )
    for i in range(5000):
        params = identity.copy() if i % 2 else {}
        params["type"] = rng.choice(("stdout", "stderr"))
        params["data"] = rng.choice(("", "x" * 200, "\r\n\t", 'a"b\\c', "\u03bb\U0001f44b", "\x00"))
        if i % 3:
            params["isBase64"] = i % 5 == 0
        row = json.dumps(
            {"method": "onStdIO", "params": params},
            ensure_ascii=i % 7 == 0,
            separators=None if i % 11 == 0 else (",", ":"),
        ).encode()
        yield row + rng.choice((b"", b"\r", b" \t"))
        pos = rng.randrange(len(row) + 1)
        yield row[:pos] + rng.choice(changes) + row[pos + rng.randrange(2) :]


if __name__ == "__main__":
    counts = Counter()
    for index, data in enumerate(samples()):
        expected = reference(data)
        if accepted(data) != expected:
            raise AssertionError(f"Case {index}, expected {expected} for {data!r}")
        counts["accepted" if expected else "rejected"] += 1
    print(
        f"{counts.total()} log events matched the reference, {counts['accepted']} valid and {counts['rejected']} invalid"
    )
