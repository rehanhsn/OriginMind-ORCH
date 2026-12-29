"""Exercise the checkout commands against disposable projects and broken installs."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import __version__, cli, doctor, paths, routing
from app.project import project
from app.project_files import DiscoveryError


CASE = """import unittest
class Sample(unittest.TestCase):
    def test_total(self):
        self.assertEqual(5, 5)
"""


class FieldChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / ".state"
        self.enter_patch(patch.object(paths, "DATA_DIR", self.data))
        self.visible = self.root / "test_visible.py"
        self.visible.write_text(CASE, encoding="utf8")

    def enter_patch(self, change):
        change.start()
        self.addCleanup(change.stop)

    def report(self, *args, expected=0):
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            code = cli.main([*args, "--json"])
        self.assertEqual(code, expected, err.getvalue())
        self.assertEqual(err.getvalue(), "")
        return json.loads(out.getvalue())

    def test_builtin_probe_is_offline_and_leaves_no_state(self):
        with patch("app.models.load_key", side_effect=AssertionError):
            result = self.report("doctor")
        self.assertTrue(result["ok"])
        self.assertEqual(result["version"], __version__)
        self.assertEqual({c["name"] for c in result["checks"]},
                         {"routing", "runner", "storage", "examples"})
        self.assertEqual(list(self.root.iterdir()), [self.visible])

    def test_project_check_never_imports_code_or_exposes_contents(self):
        marker = self.root / "touched"
        self.visible.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
                                "import missing_vendor\n" + CASE, encoding="utf8")
        (self.root / ".env.local").write_text("PRIVATE_VALUE")
        result = self.report("doctor", str(self.root))
        self.assertFalse(marker.exists())
        self.assertTrue(result["ok"])
        warning, = [c for c in result["checks"] if c["status"] == "warning"]
        self.assertIn("missing_vendor", warning["message"])
        self.assertNotIn("PRIVATE_VALUE", str(result))
        self.assertNotIn("touched", str(result))

    def test_multiple_problems_produce_independent_remedies(self):
        self.visible.unlink()
        self.data.write_text("not a directory")
        with patch.object(paths, "EXAMPLES", self.root), \
                patch.object(doctor, "run_tests", side_effect=subprocess.TimeoutExpired("probe", 15)):
            result = self.report("doctor", str(self.root), expected=1)
        self.assertFalse(result["ok"])
        self.assertEqual({c["name"] for c in result["checks"] if c["status"] == "error"},
                         {"runner", "storage", "examples", "discovery"})
        self.assertIn("ORIGINMIND_HOME", str(result))
        self.assertEqual(self.data.read_text(), "not a directory")

    def test_broken_profile_is_reported_without_silent_fallback(self):
        profile = self.root / "override.json"
        healthy = json.loads(routing.PROFILE.read_text())
        with patch.object(routing, "LOCAL_PROFILE", profile):
            for bad in ("{", "null", "[]", "{}", '{"standard": 7}'):
                profile.write_text(bad)
                with self.assertRaisesRegex(ValueError, "routing profile"):
                    routing.load_profile()
            for n in (True, -1, 1000, 0.5):
                healthy["standard"]["wins"]["A"] = n
                profile.write_text(json.dumps(healthy))
                with self.assertRaisesRegex(ValueError, "routing profile"):
                    routing.load_profile()
            self.assertIn("routing_profile.json", str(self.report("doctor", expected=1)))
            with redirect_stderr(StringIO()) as err:
                self.assertEqual(cli.main(["run", "--draft", "Press J.", "--plan"]), 2)
            self.assertIn("routing profile", err.getvalue())

    def test_missed_failure_stops_before_execution_then_runs_after_fix(self):
        folder = self.root / "tests" / "unit"
        folder.mkdir(parents=True)
        (folder / "test_hidden.py").write_text(CASE.replace("5, 5", "5, 6"))
        report = self.report("doctor", str(self.root), expected=1)
        self.assertIn("tests/unit/__init__.py", str(report))
        preview = self.report("project", str(self.root))
        self.assertEqual(preview["status"], "preview")
        self.assertIn("test_hidden.py", preview["inventory"]["discovery_issues"][0])
        with patch("app.project.run_tests", side_effect=AssertionError):
            stopped = self.report("project", str(self.root), "--run", expected=2)
        self.assertEqual(stopped["error"]["kind"], "discovery")
        self.assertEqual(stopped["patch"], "")
        (folder / "__init__.py").touch()
        failed = self.report("project", str(self.root), "--run", expected=1)
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(len(failed["baseline"]["ids"]), 2)
        self.assertIn("test_hidden", failed["baseline"]["failures"][0])

    def test_collision_requires_unique_modules_or_package(self):
        folder = self.root / "tests"
        folder.mkdir()
        (folder / self.visible.name).write_text(CASE)
        with self.assertRaisesRegex(DiscoveryError, "duplicate"):
            project(self.root, run=True)
        (folder / "__init__.py").touch()
        self.assertEqual(len(project(self.root, run=True)["baseline"]["ids"]), 2)

    def test_package_loader_cannot_silently_hide_a_test_file(self):
        folder = self.root / "tests"
        folder.mkdir()
        (folder / "__init__.py").write_text("def load_tests(loader, tests, pattern): return tests\n")
        (folder / "test_hidden.py").write_text(CASE)
        with self.assertRaisesRegex(DiscoveryError, "test_hidden.py"):
            project(self.root, run=True)

    def test_helpers_allowed_but_uncollected_test_functions_stop_success(self):
        helper = self.root / "test_helpers.py"
        helper.write_text("def price(): return 1\n")
        self.assertEqual(project(self.root, run=True)["status"], "passed")
        helper.write_text("def test_price(): assert False\n")
        with self.assertRaisesRegex(DiscoveryError, "test_helpers.py"):
            project(self.root, run=True)

    def test_timeout_json_has_no_command_or_patch(self):
        with patch("app.project.run_tests", side_effect=subprocess.TimeoutExpired("private", 2)):
            report = self.report("project", str(self.root), "--run", "--timeout", "2", expected=3)
        self.assertEqual(report["status"], "stopped")
        self.assertEqual(report["error"]["kind"], "timeout")
        self.assertNotIn("private", str(report))
        self.assertEqual(report["patch"], "")

    def test_syntax_error_identifies_file_without_source(self):
        self.visible.write_text("def PRIVATE_VALUE(:\n")
        for command, code in (("doctor", 1), ("project", 2)):
            with self.subTest(command=command):
                report = self.report(command, str(self.root), expected=code)
                self.assertIn("test_visible.py", str(report))
                self.assertNotIn("PRIVATE_VALUE", str(report))
