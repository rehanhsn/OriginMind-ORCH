"""Check both published hashes and install the exact wheel from one package index."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.error import HTTPError
from urllib.request import urlopen
import venv


HOSTS = {"testpypi": "test.pypi.org", "pypi": "pypi.org"}


def verify(host, directory, version):
    wheel = directory / f"originmind-{version}-py3-none-any.whl"
    source = directory / f"originmind-{version}.tar.gz"
    expected = {path.name: sha256(path.read_bytes()).hexdigest() for path in (wheel, source)}
    url = f"https://{host}/pypi/originmind/{version}/json"
    for attempt in range(12):
        try:
            with urlopen(url, timeout=20) as response:
                files = json.load(response)["urls"]
        except HTTPError as exc:
            if exc.code != 404:
                raise
            files = []
        actual = {row["filename"]: row["digests"]["sha256"] for row in files if not row["yanked"]}
        if actual == expected:
            print(f"Verified wheel and source archive on {host}.")
            return expected[wheel.name]
        if any(expected.get(name) != digest for name, digest in actual.items()):
            raise SystemExit(f"Files on {host} differ from the GitHub release")
        if attempt < 11:
            time.sleep(10)
    raise SystemExit(f"Both files are not yet available on {host}")


def install(command, root, version):
    """The JSON metadata can arrive before pip's simple index lists the wheel."""
    for attempt in range(6):
        result = subprocess.run(command, cwd=root, stderr=subprocess.PIPE, text=True)
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        if not result.returncode:
            return
        missing = f"No matching distribution found for originmind=={version}"
        if attempt == 5 or missing not in result.stderr:
            result.check_returncode()
        print("Waiting for the pinned wheel to appear in the install index.", flush=True)
        time.sleep(10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", choices=HOSTS)
    parser.add_argument("tag", type=str)
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", args.tag):
        parser.error("Expected a release tag such as v0.1.0")
    host = HOSTS[args.index]
    version = args.tag[1:]
    digest = verify(host, args.dist, version)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        venv.create(root, with_pip=True)
        python = root / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        requirements = root / "release.txt"
        requirements.write_text(f"originmind=={version} --hash=sha256:{digest}\n", encoding="ascii")
        install([python, "-m", "pip", "--isolated", "install", "--disable-pip-version-check",
                 "--index-url", f"https://{host}/simple/", "--only-binary=:all:", "--no-cache-dir",
                 "--no-deps", "--require-hashes", "-r", requirements], root, version)
        check = Path(__file__).with_name("check_install.py").resolve()
        subprocess.run([python, "-I", check], check=True, cwd=root)


if __name__ == "__main__":
    main()
