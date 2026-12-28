"""Keep the checkout commands and installed command dispatcher in sync."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import __version__, cli, paths


class PackageTests(unittest.TestCase):
    def test_version_and_command_help(self):
        with redirect_stdout(StringIO()) as out, self.assertRaises(SystemExit) as stop:
            cli.main(["--version"])
        self.assertEqual(stop.exception.code, 0)
        self.assertEqual(out.getvalue().strip(), f"OriginMind {__version__}")
        for command in [*cli.COMMANDS, "example"]:
            with self.subTest(command=command), redirect_stdout(StringIO()) as out:
                with self.assertRaises(SystemExit) as stop:
                    cli.main([command, "--help"])
                self.assertEqual(stop.exception.code, 0)
                self.assertIn(f"originmind {command}", out.getvalue())

    def test_no_arguments_or_unknown_command_never_runs_a_workflow(self):
        with patch("app.cli.import_module") as load, redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main([]), 0)
            self.assertIn("example repair", out.getvalue())
            for argv in (["unknown"], ["example", "unlisted"]):
                with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as stop:
                    cli.main(argv)
                self.assertEqual(stop.exception.code, 2)
            load.assert_not_called()

    def test_plan_is_offline_and_preserves_json(self):
        with redirect_stdout(StringIO()) as out, patch("app.plan.load_key") as load:
            self.assertEqual(cli.main(["plan", "Plan introduction and contact", "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["provider"], "offline")
        load.assert_not_called()

    def test_error_status_is_preserved(self):
        with redirect_stderr(StringIO()) as err:
            self.assertEqual(cli.main(["run", "unsupported workflow"]), 2)
        self.assertIn("Stopped", err.getvalue())

    def test_checkout_and_installed_state_locations(self):
        with patch.dict(os.environ, {"ORIGINMIND_HOME": ""}):
            self.assertEqual(paths.data_directory(), paths.PACKAGE.parent / ".originmind")
            with patch.object(paths, "CHECKOUT", False):
                self.assertEqual(paths.data_directory(), Path.home() / ".originmind")

    def test_data_directory_override_has_no_setup_side_effect(self):
        with TemporaryDirectory() as directory:
            location = Path(directory) / "new data"
            with patch.dict(os.environ, {"ORIGINMIND_HOME": str(location)}):
                self.assertEqual(paths.data_directory(), location.resolve())
                self.assertFalse(location.exists())

    def test_examples_and_routing_profile_are_valid_json(self):
        for name in ("cycle", "runtime", "users", "ambiguous", "verify-first"):
            self.assertTrue(json.loads((paths.EXAMPLES / f"{name}.json").read_text(encoding="utf8")))
        self.assertTrue(json.loads((paths.PACKAGE / "routing_profile.json").read_text(encoding="utf8")))
