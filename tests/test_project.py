"""Real child interpreters exercise the project runner on temporary Python trees."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app.project import main, project, verify
from app.project_files import run_tests, snapshot
from examples.project import SHIPPING, create


FIX = "shipping.py:fee"
EDIT = ("shipping.py", "> 50", ">= 50")


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        create(self.root)
        self.source = self.root / "shipping.py"
        self.tests = self.root / "tests" / "test_shipping.py"

    def test_preview_never_imports_or_runs_project(self):
        self.source.write_text("import uninstalled_dependency\nraise RuntimeError()\n")
        (self.root / "requirements.txt").write_text("uninstalled_dependency")
        with patch("app.project_files.subprocess.run", side_effect=AssertionError):
            result = project(self.root)
        self.assertEqual(result["status"], "preview")
        self.assertEqual(result["inventory"]["external_imports"], ["uninstalled_dependency"])
        self.assertEqual(result["inventory"]["manifests"], ["requirements.txt"])

    def test_boundary_repair_real_suite_and_unchanged_source(self):
        before = snapshot(self.root)
        report = project(self.root, fix=FIX, run=True)
        self.assertEqual(report["status"], "review")
        self.assertEqual(len(report["baseline"]["failures"]), 1)
        self.assertEqual(report["baseline"]["ids"], report["confirmation"]["ids"])
        self.assertIn("+    return 0 if total >= 50 else 5", report["patch"])
        self.assertNotIn("test_shipping", report["patch"])
        self.assertEqual(snapshot(self.root), before)

    def test_healthy_baseline_needs_no_automatic_repair(self):
        self.source.write_text(SHIPPING.replace("> 50", ">= 50"))
        report = project(self.root, fix=FIX, run=True)
        self.assertEqual((report["status"], report["patch"], report["trials"]), ("passed", "", []))

    def test_root_tests_are_included_alongside_tests_directory(self):
        (self.root / "test_extra.py").write_text(
            "import unittest\nclass Extra(unittest.TestCase):\n    def test_root(self): pass\n")
        self.assertEqual(len(project(self.root, run=True)["baseline"]["ids"]), 4)
        (self.root / "tests" / "__init__.py").touch()
        self.assertEqual(len(project(self.root, run=True)["baseline"]["ids"]), 4)

    def test_multi_file_edit_changes_only_the_copy(self):
        (self.root / "prices.py").write_text("THRESHOLD = 99\n")
        self.source.write_text("from prices import THRESHOLD\n" + SHIPPING)
        before = snapshot(self.root)
        edits = [("shipping.py", "> 50", ">= THRESHOLD"), ("prices.py", "99", "50")]
        result = project(self.root, edits=edits, run=True)
        self.assertEqual(result["status"], "review")
        self.assertIn("+++ b/prices.py", result["patch"])
        self.assertIn("+++ b/shipping.py", result["patch"])
        self.assertEqual(snapshot(self.root), before)

    def test_failed_or_ambiguous_changes_never_return_a_patch(self):
        wrong = project(self.root, edits=[("shipping.py", "50", "99")], run=True)
        self.assertEqual((wrong["status"], wrong["patch"]), ("rejected", ""))
        self.source.write_text(SHIPPING.replace("total > 50", "total > 50 or total > 50"))
        ambiguous = project(self.root, fix=FIX, run=True)
        self.assertEqual((ambiguous["status"], ambiguous["patch"]), ("ambiguous", ""))

    def test_scope_and_ambiguity_validation(self):
        for name in ("../shipping.py", str(self.source), "tests/test_shipping.py", ".env", "missing.py"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                project(self.root, edits=[(name, "foo", "bar")])
        with self.assertRaises(ValueError):
            project(self.root, edits=[EDIT, EDIT])
        with self.assertRaisesRegex(ValueError, "unique"):
            project(self.root, edits=[("shipping.py", "total", "price")], run=True)
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            run_tests("test", {"../escape.py": b""}, 2)

    def test_link_is_rejected(self):
        try:
            (self.root / "alias.py").symlink_to(self.source)
        except OSError:
            # Windows can require a privilege to create links. Simulate its junction flag.
            original = Path.lstat
            def junction(path):
                if path == self.source:
                    return Mock(st_mode=stat.S_IFREG, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
                return original(path)

            with patch.object(Path, "lstat", junction), self.assertRaisesRegex(ValueError, "links"):
                project(self.root)
            return
        with self.assertRaisesRegex(ValueError, "links"):
            project(self.root)

    def test_omits_local_secrets_and_does_not_forward_environment(self):
        (self.root / ".env.local").write_text("example")
        (self.root / "credentials.json").write_text("{}")
        self.tests.write_text("""import os, pathlib, unittest
class Local(unittest.TestCase):
    def test_isolation(self):
        self.assertNotIn('PROJECT_TEST_PRIVATE', os.environ)
        self.assertFalse(pathlib.Path('.env.local').exists())
        self.assertFalse(pathlib.Path('credentials.json').exists())
        pathlib.Path('scratch.txt').write_text('local')
""")
        with patch.dict(os.environ, PROJECT_TEST_PRIVATE="private"):
            self.assertEqual(project(self.root, run=True)["status"], "passed")
        self.assertFalse((self.root / "scratch.txt").exists())

    def test_mutating_tests_and_empty_suite_are_rejected(self):
        self.tests.write_text("import pathlib\npathlib.Path('shipping.py').write_text('changed')\n")
        with self.assertRaisesRegex(ValueError, "modified"):
            project(self.root, run=True)
        self.assertEqual(self.source.read_text(), SHIPPING)
        self.tests.write_text("")
        with self.assertRaisesRegex(ValueError, "No active"):
            project(self.root, run=True)

    def test_timeout_stops_before_any_patch(self):
        self.tests.write_text("import time\ntime.sleep(15)\n")
        with redirect_stderr(StringIO()) as err:
            code = main([str(self.root), "--run", "--fix", FIX, "--timeout", "1"])
        self.assertEqual(code, 3)
        self.assertIn("timeout", err.getvalue())

    def test_suite_identity_and_exclusions_must_match(self):
        baseline = dict(ids=["one", "two"], skipped=[], passed=False)
        for update in (dict(ids=["one"]), dict(skipped=["two"])):
            self.assertFalse(verify("verify", baseline, {**baseline, **update, "passed": True}))

    def test_confirmation_failure_and_stale_source_block_review(self):
        good = dict(ids=["test"], skipped=[], passed=True)
        bad = dict(good, passed=False)
        with patch("app.project.run_tests", side_effect=[bad, good, bad]):
            report = project(self.root, run=True, edits=[EDIT])
        self.assertEqual((report["status"], report["patch"]), ("rejected", ""))
        with patch("app.project.run_tests", return_value=good), patch("app.project.snapshot", return_value={}):
            with self.assertRaisesRegex(ValueError, "changed"):
                project(self.root, run=True, edits=[EDIT])

    def test_cli_json_and_patch_output(self):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(main([str(self.root), "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "preview")
        proc = subprocess.run([sys.executable, "-m", "app.project", str(self.root),
                               "--run", "--patch", "--fix", FIX], capture_output=True, timeout=30,
                              cwd=Path(__file__).resolve().parents[1], check=True)
        self.assertTrue(proc.stdout.startswith(b"--- a/shipping.py\n+++ b/shipping.py\n"))
