"""Exercise the application using the installed SDK and an unrelated working directory."""
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import release_check
from originmind import Orchestrator, Result


PIN = "python -m pip install sample-shop==1.2.3"
CHANGELOG = """# Changelog

## 2.0.0 in development

## [1.2.3](https://github.com/example/shop/releases/tag/v1.2.3)

## [1.2.2](https://github.com/example/shop/releases/tag/v1.2.2)
"""


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.changelog = self.root / "CHANGELOG.md"
        self.changelog.write_text(CHANGELOG, encoding="utf8")
        self.guide = self.root / "Quick start.md"
        self.guide.write_text(PIN, encoding="utf8")

    def run_cli(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, "-I", "-m", "release_check", "--package", "sample-shop",
             self.guide.name, *args], cwd=self.root, text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        return result

    def test_installed_client_reviews_markdown_and_nested_html(self):
        self.assertTrue(version("originmind-release-check"))
        page = self.root / "package.html"
        page.write_text("Intro\n<code>python -m pip install <span>sample-shop==1.2.3</span></code>")
        output = self.run_cli(page.name, "--json")
        data = json.loads(output.stdout)
        self.assertEqual(data["version"], "1.2.3")
        self.assertTrue(data["passed"])
        self.assertEqual([row["line"] for row in data["checks"]], [1, 2])
        self.assertEqual(output.stderr, "")

    def test_verified_suggestion_cannot_turn_a_stale_file_green(self):
        self.guide.write_text(PIN + "\n    " + PIN.replace("1.2.3", "1.2.2"))
        original = self.guide.read_bytes()
        data = json.loads(self.run_cli("--json", status=1).stdout)
        self.assertFalse(data["passed"])
        first, second = data["checks"]
        self.assertTrue(first["ok"])
        self.assertFalse(second["ok"])
        self.assertEqual(second["line"], 2)
        self.assertEqual(second["issues"], ["Expected the published version 1.2.3."])
        self.assertEqual(second["suggestion"], PIN)
        self.assertEqual(self.guide.read_bytes(), original)

    def test_style_can_fail_even_when_version_is_right(self):
        row = release_check.review(Orchestrator(), "sample-shop", "1.2.3", "pip install sample-shop==1.2.3")
        self.assertFalse(row["ok"])
        self.assertEqual(len(row["issues"]), 1)
        self.assertIn("exact", row["issues"][0])
        self.assertEqual(row["suggestion"], PIN)

    def test_unverified_correction_is_never_displayed(self):
        row = release_check.review(Orchestrator(max_revisions=0), "sample-shop", "1.2.3",
                                   "pip install sample-shop")
        self.assertFalse(row["ok"])
        self.assertIsNone(row["suggestion"])

    def test_unchecked_answer_cannot_pass_even_when_text_matches(self):
        class Unchecked:
            def review(self, *args, **kwargs):
                return Result("accepted", {"attempts": [{"draft": PIN, "criticism": (), "failures": ()}]},
                              {"command": "review"}, answer=PIN, verified=None)

        row = release_check.review(Unchecked(), "sample-shop", "1.2.3", PIN)
        self.assertFalse(row["ok"])
        self.assertIsNone(row["suggestion"])

    def test_missing_or_unrelated_evidence_cannot_approve_a_file(self):
        for history in ([], [{"draft": "other", "criticism": (), "failures": ()}],
                        [{"draft": PIN, "criticism": (), "failures": ("veto",)}]):
            with self.subTest(history=history):
                class Inconsistent:
                    def review(self, *args, **kwargs):
                        return Result("accepted", {"attempts": history}, {"command": "review"},
                                      answer=PIN, verified=True)

                row = release_check.review(Inconsistent(), "sample-shop", "1.2.3", PIN)
                self.assertFalse(row["ok"])
                self.assertTrue(row["issues"])
                self.assertIsNone(row["suggestion"])

    def test_missing_package_is_a_failed_check(self):
        self.guide.write_text(PIN.replace("sample-shop", "sample-shop-client"))
        result = self.run_cli(status=1)
        self.assertIn("No direct pip install", result.stdout)

    def test_command_text_is_never_executed_or_echoed(self):
        self.guide.write_text(PIN + " && echo private-marker > executed.txt")
        result = self.run_cli(status=1)
        self.assertNotIn("private-marker", result.stdout + result.stderr)
        self.assertIn("Suggested command: " + PIN, result.stdout)
        self.assertFalse((self.root / "executed.txt").exists())

    def test_mismatched_tag_cannot_fall_back_to_an_older_release(self):
        self.changelog.write_text(CHANGELOG.replace("tag/v1.2.3", "tag/v9.9.9"))
        self.assertIn("matching", self.run_cli(status=2).stderr)

    def test_no_release_or_missing_input_is_an_error(self):
        self.assertEqual(self.run_cli("missing.md", status=2).stdout, "")
        self.changelog.write_text("# No releases yet")
        self.assertIn("missing published", self.run_cli(status=2).stderr)
