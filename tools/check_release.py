"""Verify the two distributions against this checkout before releasing them."""
import argparse
from email.parser import BytesParser
from hashlib import sha256
from pathlib import Path
import re
import tarfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def require(condition, detail):
    if not condition:
        raise SystemExit(detail)


def check_files(archive, names, expected):
    actual = set(names)
    require(len(names) == len(actual), f"Duplicate path in {archive}")
    require(actual == expected, f"Unexpected or missing files in {archive}: {sorted(actual ^ expected)}")


def check_metadata(data, version):
    info = BytesParser().parsebytes(data)
    require(info["Name"] == "originmind" and info["Version"] == version, "Wrong project or version")
    require(info["Requires-Python"] == ">=3.10", "Unexpected Python support range")


def check(directory, tag=None):
    match = re.search(r'^__version__ = "(\d+\.\d+\.\d+(?:\.dev\d+)?)"$',
                      (ROOT / "app/__init__.py").read_text(), re.M)
    require(match, "Missing release version")
    version = match[1]
    require(tag is None or ".dev" not in version, "Development builds cannot be released")
    require(tag is None or tag == "v" + version, "Tag and package version disagree")
    stem = "originmind-" + version
    wheel = directory / (stem + "-py3-none-any.whl")
    source = directory / (stem + ".tar.gz")
    require(set(directory.iterdir()) == {wheel, source}, "Expected exactly one wheel and one source archive")
    require(not wheel.is_symlink() and not source.is_symlink(), "Unexpected distribution link")

    payload = {"app/routing_profile.json", "app/py.typed"}
    payload.update(f"examples/{name}.json" for name in ("ambiguous", "cycle", "runtime", "users", "verify-first"))
    for folder in ("app", "examples"):
        payload.update(p.relative_to(ROOT).as_posix() for p in (ROOT / folder).glob("*.py"))
    installed = {"originmind/" + path.removeprefix("app/"): path for path in payload}
    info = stem + ".dist-info/"
    metadata = {info + name for name in ("METADATA", "WHEEL", "RECORD", "entry_points.txt",
                                         "top_level.txt", "licenses/LICENSE")}
    with zipfile.ZipFile(wheel) as archive:
        check_files(wheel, archive.namelist(), installed.keys() | metadata)
        check_metadata(archive.read(info + "METADATA"), version)
        for name, path in installed.items():
            require(archive.read(name) == (ROOT / path).read_bytes(), f"Wheel differs from {path}")

    tracked = payload | {"LICENSE", "MANIFEST.in", "README.md", "docs/package.md",
                         "pyproject.toml", "tools/check_install.py"}
    tracked.update(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").glob("*.py"))
    generated = {"PKG-INFO", "setup.cfg"}
    generated.update("originmind.egg-info/" + name for name in
                     ("PKG-INFO", "SOURCES.txt", "dependency_links.txt", "entry_points.txt", "top_level.txt"))
    with tarfile.open(source) as archive:
        require(all(m.isfile() or m.isdir() for m in archive), "Unexpected archive link or special file")
        names = [m.name for m in archive if m.isfile()]
        check_files(source, names, {stem + "/" + name for name in tracked | generated})
        check_metadata(archive.extractfile(stem + "/PKG-INFO").read(), version)
        for path in tracked:
            data = archive.extractfile(stem + "/" + path).read()
            require(data == (ROOT / path).read_bytes(), f"Source archive differs from {path}")
    return {file.name: sha256(file.read_bytes()).hexdigest() for file in (source, wheel)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag")
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    for name, digest in check(args.dist, args.tag).items():
        print(f"{digest}  {name}")
