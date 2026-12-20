"""Build the standalone checker or the GitHub release assets."""

import argparse
import hashlib
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
APP = "playwright-shard-check"
RUNTIME = (
    "blobcheck.py",
    "shardcheck.py",
    "demo.py",
    "discovery.py",
    "inventory.py",
    "inventory.cjs",
)


ACTION = (
    "action.yml",
    "LICENSE",
    "src/action.py",
    "src/shardcheck.py",
    "src/blobcheck.py",
    "src/inventory.py",
)


def _archive(output, files):
    output.parent.mkdir(parents=True, exist_ok=True)
    # Store files without compression so zlib versions cannot alter the digest.
    with ZipFile(output, "w") as archive:
        for name, data in files:
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data.replace(b"\r\n", b"\n"))
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    return f"{digest}  {output.name}\n".encode("utf-8")


def build(output):
    if output.suffix != ".pyz":
        raise ValueError("output must end with .pyz")
    files = [("__main__.py", b"from shardcheck import main\nraise SystemExit(main())\n")]
    files.append(("LICENSE", (ROOT / "LICENSE").read_bytes()))
    files.extend((name, (ROOT / "src" / name).read_bytes()) for name in RUNTIME)
    return _archive(output, files)


def release(folder):
    from src.shardcheck import VERSION

    names = (ROOT / "scripts/release-files.txt").read_text(encoding="utf-8").splitlines()
    files = []
    for name in sorted(names):
        path = ROOT / name
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError(f"invalid release source {name!r}")
        files.append((f"{APP}/{name}", path.read_bytes()))
    checksums = build(folder / f"{APP}.pyz")
    checksums += _archive(folder / f"{APP}-{VERSION}.zip", files)
    action = [(f"{APP}/{name}", (ROOT / name).read_bytes()) for name in ACTION]
    checksums += _archive(folder / f"{APP}-action-{VERSION}.zip", action)
    (folder / "SHA256SUMS").write_bytes(checksums)
    return checksums


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", help="single .pyz output path")
    parser.add_argument(
        "--release", type=Path, metavar="DIR", help="build CLI, sources, Action and SHA256SUMS"
    )
    args = parser.parse_args()
    if args.release and args.output:
        parser.error("choose one output path or --release DIR")
    if args.release:
        result = release(args.release)
    else:
        result = build(args.output or Path(f"dist/{APP}.pyz"))
    # Keep sha256sum input portable under Git Bash.
    sys.stdout.buffer.write(result)
