"""Compare an independent test plan with completed Playwright test attempts."""

import json
from collections import namedtuple
from heapq import nsmallest
from pathlib import Path

from blobcheck import unique_object


def _read_plan(path, label):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"{label} requires a regular file")
    with path.open("rb") as source:
        data = source.read(32 * 1024 * 1024 + 1)
    if len(data) > 32 * 1024 * 1024:
        raise ValueError(f"{label} exceeds 32 MiB")
    try:
        plan = json.loads(data, object_pairs_hook=unique_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"invalid {label} JSON") from exc
    del data
    if not isinstance(plan, dict) or type(plan.get("version")) is not int or plan["version"] != 1:
        raise ValueError(f"expected version 1 in {label}")
    return plan


class Suite(namedtuple("_Suite", "files projects tests")):
    """Match one job's declared selection before reading its attempts."""

    __slots__ = ()

    def verify(self, files, projects, declared):
        if self.files != files:
            missing = len(self.files - files)
            extra = len(files - self.files)
            raise ValueError(f"suite files differ ({missing} missing, {extra} unexpected)")
        if self.projects != projects:
            raise ValueError("suite projects differ from plan")
        if self.tests is not None and self.tests != declared.keys():
            missing = len(self.tests - declared.keys())
            extra = len(declared) + missing - len(self.tests)
            raise ValueError(f"suite test IDs differ ({missing} missing, {extra} unexpected)")


def _distinct(values, *, paths=False, ids=False):
    if (
        not isinstance(values, list)
        or not values
        or not all(
            isinstance(value, str) and value.strip() and "\x00" not in value for value in values
        )
    ):
        raise ValueError("suite files, projects and test IDs must be nonempty lists of names")
    result = frozenset(v.replace("\\", "/") if paths else v for v in values)
    if ids and any(len(value) > 512 for value in result):
        raise ValueError("test IDs cannot exceed 512 characters")
    if len(result) != len(values):
        raise ValueError("duplicate file, project or test ID in named suite")
    return result


def _suite_entries(plan):
    suites = plan.get("suites")
    if (
        plan.keys() - {"version", "suites", "projects", "tests"}
        or not isinstance(suites, dict)
        or not 1 <= len(suites) <= 1024
    ):
        raise ValueError("suite plan requires a suites object with 1..1024 ZIP names")
    for field in ("projects", "tests"):
        if field in plan and (
            not isinstance(plan[field], dict) or plan[field].keys() != suites.keys()
        ):
            raise ValueError(f"{field} must supply exactly the ZIP names from suites")
    for name, files in suites.items():
        yield (
            name,
            Suite(
                _distinct(files, paths=True),
                _distinct(plan["projects"][name]) if "projects" in plan else None,
                _distinct(plan["tests"][name], ids=True) if "tests" in plan else None,
            ),
        )


def load_suites(paths):
    """Use the caller's explicit plan list, never infer jobs from downloaded files."""
    if not isinstance(paths, (list, tuple)):
        paths = [paths]
    if not 1 <= len(paths) <= 1024:
        raise ValueError("supply 1..1024 suite plan files")
    expected = {}
    fields = None
    size = 0
    for path in paths:
        size += Path(path).stat().st_size
        if size > 32 * 1024 * 1024:
            raise ValueError("combined suite plan exceeds 32 MiB")
        plan = _read_plan(path, "suite plan")
        if fields is not None and fields != plan.keys():
            raise ValueError("all suite plans must use the same fields for projects and tests")
        fields = set(plan)
        for name, suite in _suite_entries(plan):
            if name in expected:
                raise ValueError("duplicate ZIP name across suite plans")
            expected[name] = suite
        if len(expected) > 1024:
            raise ValueError("combined suite plan exceeds 1024 ZIP names")
    if len(set(expected.values())) != len(expected):
        raise ValueError("ambiguous named suites. Supply distinct file, project or test ID sets")
    return expected


def load_inventory(path, unique_tests):
    plan = _read_plan(path, "inventory")
    tests = plan.get("tests")
    if (
        not isinstance(tests, list)
        or not tests
        or not all(isinstance(key, str) and key.strip() and len(key) <= 512 for key in tests)
    ):
        raise ValueError("inventory requires a nonempty list of test IDs")
    return Inventory(tests, unique_tests)


class Inventory:
    """Retain each expected ID once. Retries and shared setup are idempotent."""

    def __init__(self, tests, unique_tests):
        # Zero means unseen. Store the first shard in the same table as membership.
        self.expected = dict.fromkeys(tests, 0)
        self.extra = set()
        self.unique_tests = unique_tests
        self.overlaps = 0
        self.examples = []

    def add(self, test_id, slot):
        first = self.expected.get(test_id)
        if first is None:
            self.extra.add(test_id)
        elif not first:
            self.expected[test_id] = slot
        elif self.unique_tests and first != slot and first != -1:
            # Mark the ID in place. A third shard cannot inflate this count.
            self.expected[test_id] = -1
            self.overlaps += 1
            if len(self.examples) < 5 or test_id < self.examples[-1][0]:
                self.examples.append((test_id, sorted((first, slot))))
                self.examples.sort()
                del self.examples[5:]

    def issues(self):
        issues = []
        missing = sum(1 for slot in self.expected.values() if not slot)
        if missing:
            keys = (key for key, slot in self.expected.items() if not slot)
            issues.append(f"missing test IDs ({missing}): {nsmallest(5, keys)!a}")
        if self.extra:
            issues.append(f"unexpected test IDs ({len(self.extra)}): {nsmallest(5, self.extra)!a}")
        if self.overlaps:
            examples = ", ".join(
                f"{key!a} on {first} and {second}" for key, (first, second) in self.examples
            )
            issues.append(f"test IDs on multiple shards ({self.overlaps}): {examples}")
        return issues
