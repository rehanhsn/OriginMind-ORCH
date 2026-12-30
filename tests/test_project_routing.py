"""Compare real project tests, keep the grader separate and protect the checkout."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import cli
from app.project_cases import case, check
from app.project_routing import GRADER, evaluate
from app.routing import repair_plan
from examples.project import create, SHIPPING


class ProjectRoutingTests(unittest.TestCase):
    def run_json(self, *args):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(["project-routing", *args, "--json"]), 0)
        return json.loads(out.getvalue())

    def test_all_routes_and_independent_checks(self):
        data = self.run_json()
        rows = {item["case"]: item["results"] for item in data["cases"]}
        self.assertEqual({name: row["routed"]["route"] for name, row in rows.items()},
                         dict(wording="first", discovery="keep", checkout="search",
                              receipt="search", shipping="together", rounding="keep"))
        self.assertEqual(data["summary"]["routed"],
                         dict(verified=5, missed=1, blocked=0, trials=6, files=6))
        self.assertEqual(data["summary"]["search"]["trials"], 8)
        self.assertEqual(data["suite_runs"], 22)
        self.assertEqual(rows["checkout"]["first"]["status"], "blocked")
        self.assertIsNone(rows["checkout"]["first"]["grade"])
        self.assertEqual([trial["passed"] for trial in rows["checkout"]["routed"]["attempts"]],
                         [False, False, True])
        self.assertEqual(rows["receipt"]["together"]["status"], "missed")
        self.assertEqual(rows["receipt"]["routed"]["selected"], ["receipt.py"])
        self.assertEqual(rows["rounding"]["routed"]["selected"], [])
        self.assertEqual(rows["rounding"]["routed"]["status"], "missed")
        self.assertEqual(rows["discovery"]["routed"]["status"], "verified")

    def test_grading_cannot_redirect_a_choice(self):
        files, edits, _ = case("receipt")
        with patch("app.project_routing.repair_plan", wraps=repair_plan) as choose:
            result = evaluate("unrelated", files, edits, check(
                "from receipt import charge", "self.assertEqual(charge(50), 55)"))
        choose.assert_called_once_with(1, 2)
        row = result["results"]["routed"]
        self.assertEqual(row["status"], "missed")
        self.assertEqual(row["selected"], ("receipt.py",))
        self.assertEqual(len(row["attempts"]), 1)

    def test_non_running_checks_cannot_verify(self):
        files, edits, _ = case("discovery")
        for holdout in (b"", check("", "self.skipTest('later')")):
            with self.subTest(holdout=holdout), self.assertRaises(ValueError):
                evaluate("invalid", files, edits, holdout)

    def test_unsafe_or_ambiguous_inputs_stop_before_execution(self):
        files, edits, holdout = case("wording")
        invalid = [(files, edits * 2), (files, []), (files, [("test_hint.py", "13", "12")]),
                   (files, [("wording.py", "missing expression", "0")]),
                   ({**files, GRADER + ".py": b""}, edits),
                   ({**files, "nested/test_other.py": b""}, edits)]
        with patch("app.project_routing.run_tests") as run:
            for tree, requests in invalid:
                with self.subTest(requests=requests), self.assertRaises(ValueError):
                    evaluate("invalid", tree, requests, holdout)
            run.assert_not_called()

    def test_local_requires_opt_in_and_an_external_holdout(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / "shop"
            root.mkdir()
            create(root)
            probe = root / "probe.py"
            probe.write_bytes(check("from shipping import fee", "self.assertEqual(fee(49.75), 5)"))
            args = ["--project", str(root), "--edit", "shipping.py", "> 50", ">= 50", "--holdout"]
            with patch("app.project_routing.run_tests") as run:
                for options in ([str(probe)], [str(probe), "--run"],
                                [str(probe), "--run", "--case", "wording"]):
                    with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as stop:
                        self.run_json(*args, *options)
                    self.assertEqual(stop.exception.code, 2)
                run.assert_not_called()
            outside = probe.rename(Path(folder) / "probe.py")
            result = self.run_json(*args, str(outside), "--run")
            self.assertEqual(result["summary"]["routed"]["verified"], 1)
            self.assertEqual((root / "shipping.py").read_text(), SHIPPING)
            self.assertFalse((root / (GRADER + ".py")).exists())
