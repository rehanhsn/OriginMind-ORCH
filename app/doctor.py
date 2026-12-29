"""Check OriginMind offline. An optional project is inspected without running its code."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import __version__, paths
from .project_files import inspect_project, run_tests
from .routing import load_profile


PROBE = b"""import unittest

class Probe(unittest.TestCase):
    def test_failure(self):
        self.fail()

    def test_success(self):
        pass
"""


def check_storage():
    # Probe the closest existing directory without creating user state.
    folder = paths.DATA_DIR
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    with TemporaryDirectory(dir=folder) as temp:
        (Path(temp) / "probe").write_bytes(b"ok")


def check_examples():
    for name in ("ambiguous", "cycle", "runtime", "users", "verify-first"):
        data = json.loads((paths.EXAMPLES / f"{name}.json").read_text(encoding="utf8"))
        if not isinstance(data, dict) or not data:
            raise ValueError("Invalid example")


def check_runner():
    result = run_tests("Check local unittest", {"test_probe.py": PROBE}, timeout=15)
    if (result["passed"] or result["skipped"] or len(result["ids"]) != 2
            or result["failures"] != ["test_probe.Probe.test_failure (AssertionError)"]):
        raise ValueError("Unexpected probe result")


def diagnose(root=None):
    checks = []

    def record(name, status, message):
        checks.append(dict(name=name, status=status, message=message))

    for name, probe, success, remedy in (
        ("routing", load_profile, "Active routing profile is valid.",
         "Restore routing_profile.json or refresh the training profile with routing_eval."),
        ("examples", check_examples, "Five bundled JSON examples are readable.",
         "Restore the example files or reinstall OriginMind."),
        ("storage", check_storage, "Data location or its nearest parent accepts temporary files.",
         "Set ORIGINMIND_HOME to a writable directory."),
        ("runner", check_runner, "The built-in probe detected one pass and one intentional failure.",
         "Check temporary storage and permission to start a Python child process."),
    ):
        try:
            probe()
        except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired):
            record(name, "error", remedy)
        else:
            record(name, "ok", success)

    if root is not None:
        try:
            _, info = inspect_project("Inspect test layout", root)
        except SyntaxError as exc:
            record("project", "error", f"Check Python syntax in {exc.filename} at line {exc.lineno}.")
        except (OSError, ValueError, RecursionError) as exc:
            record("project", "error", f"Check the project directory. {exc}")
        else:
            issues = info["discovery_issues"]
            if not info["tests"]:
                record("discovery", "error", "Add unittest cases in test*.py at the root or in tests/.")
            elif issues:
                for issue in issues:
                    record("discovery", "error", issue)
            else:
                record("discovery", "ok", f"{len(info['tests'])} candidate test files. Project code was not run.")
            if info["external_imports"]:
                record("imports", "warning", "The isolated runner excludes site-packages. Check imports of "
                       + ", ".join(info["external_imports"]) + ".")
    healthy = all(item["status"] != "error" for item in checks)
    return dict(version=__version__, python=sys.version.split()[0], ok=healthy, checks=checks)


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, help="Preview unittest layout and imports")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable report")
    args = parser.parse_args(argv)
    report = diagnose(args.root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"OriginMind {report['version']} | Python {report['python']} | offline")
        for item in report["checks"]:
            print(f"[{item['status']}] {item['name']} - {item['message']}")
    return int(not report["ok"])
