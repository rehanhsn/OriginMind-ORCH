"""Only visible failures can guide repairs. The final grade cannot authorize a retry."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import cli
from app.project_cases import case, challenge, check
from app.project_routing import PROBE, evaluate


class RecoveryTests(unittest.TestCase):
    def test_rounding_recovery_and_attempt_limit(self):
        for limit, status in [(1, "blocked"), (2, "verified")]:
            data = evaluate("rounding", *case("rounding"), probe=challenge("rounding"), attempts=limit)
            self.assertEqual(data["results"]["routed"]["status"], "missed")
            row = data["results"]["adaptive"]
            self.assertEqual(row["status"], status)
            self.assertEqual(len(row["attempts"]), limit)
            self.assertEqual(row["recovered"], limit == 2)
            self.assertEqual(row["attempts"][0]["files"], ())
            self.assertTrue(row["attempts"][0]["failures"])
            if limit == 1:
                self.assertIsNone(row["grade"])
                self.assertEqual(row["stop"], "attempt limit")
            else:
                self.assertEqual(row["selected"], ("packing.py",))

    def test_hidden_grade_never_guides_the_repair(self):
        files, edits, holdout = case("rounding")
        control = check("from packing import boxes", "self.assertEqual(boxes(7, 6), 7)")
        first = evaluate("first", files, edits, holdout, probe=challenge("rounding"))
        second = evaluate("second", files, edits, control, probe=challenge("rounding"))
        for key in ("selected", "attempts", "stop"):
            self.assertEqual(first["results"]["adaptive"][key], second["results"]["adaptive"][key])
        self.assertEqual(second["results"]["adaptive"]["status"], "missed")

    def test_never_accept_a_cosmetic_change(self):
        files, _, holdout = case("rounding")
        row = evaluate("noop", files, [("packing.py", "units // capacity", "(units // capacity)")],
                       holdout, probe=challenge("rounding"))["results"]["adaptive"]
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["stop"], "no alternatives")
        self.assertIsNone(row["selected"])

    def test_preserve_original_tests_even_when_the_challenge_passes(self):
        files, edits, holdout = case("receipt")
        files["test_cart.py"] = check("from cart import shipping", "self.assertEqual(shipping(49), 5)")
        wrong = check("from cart import shipping", "self.assertEqual(shipping(49), 0)")
        data = evaluate("conflict", files, edits, holdout, probe=wrong)
        self.assertEqual(data["results"]["adaptive"]["status"], "blocked")

    def test_reserved_names_identical_inputs_limits_and_timeout(self):
        files, edits, holdout = case("rounding")
        with patch("app.project_routing.run_tests") as run:
            for args in [dict(probe=holdout), dict(attempts=0), dict(attempts=17), dict(deadline=0)]:
                with self.assertRaises(ValueError):
                    evaluate("invalid", files, edits, holdout, **args)
            with self.assertRaises(ValueError):
                evaluate("invalid", {**files, PROBE + ".py": b""}, edits, holdout)
            with patch("app.project_routing.monotonic", side_effect=[0, 5]):
                with self.assertRaisesRegex(ValueError, "deadline"):
                    evaluate("invalid", files, edits, holdout, deadline=1)
            run.assert_not_called()

    def test_skipped_or_missing_challenge_is_an_error(self):
        for probe in (b"", check("", "self.skipTest('later')")):
            with self.assertRaises(ValueError):
                evaluate("invalid", *case("discovery"), probe=probe)

    def test_project_mode_requires_opt_in_and_never_changes_the_checkout(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "shop"
            root.mkdir()
            files, edits, holdout = case("rounding")
            for name, contents in files.items():
                (root / name).write_bytes(contents)
            grade = root.parent / "grade.py"
            grade.write_bytes(holdout)
            probe = root.parent / "probe.py"
            probe.write_bytes(challenge("rounding"))
            args = ["project-routing", "--project", str(root), "--edit", *edits[0],
                    "--holdout", str(grade), "--challenge", str(probe), "--json"]
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                cli.main(args)
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(cli.main(args + ["--run"]), 0)
            self.assertEqual(json.loads(out.getvalue())["summary"]["adaptive"]["verified"], 1)
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, files)
