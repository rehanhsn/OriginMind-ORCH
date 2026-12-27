"""Coordinated model edits, competing proposals and real unittest confirmation."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import coordinate
from app.project import main, project
from app.project_files import snapshot
from app.usage import Meter, ModelError
from examples.checkout import ISSUE, create, propose
from tests.test_models import response


def batch():
    return dict(diagnosis="Include the boundary in both totals.",
                edits=[dict(site="s1", expression="0 if total >= 50 else 5"),
                       dict(site="s2", expression="total if total >= 50 else total + 5")],
                checks=[dict(site="s1", argument=50, expected=0),
                        dict(site="s2", argument=50, expected=50)])


class CoordinationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "shop"
        self.root.mkdir()
        create(self.root)
        self.send = Mock()
        self.client = coordinate.Coordinator("test-only", meter=Meter(self.root.parent / "meter.db"),
                                             send=self.send)
        self.args = [str(self.root), "--bug", ISSUE, "--run", "--coordinate"]

    def run_batch(self, *plans):
        self.send.side_effect = [response(plan) for plan in plans]
        return project(self.root, issue=ISSUE, coordinated=True, propose=self.client.propose,
                       run=True, attempts=len(plans))

    def test_one_request_two_editors_and_verified_regressions(self):
        original = snapshot(self.root)
        report = self.run_batch(batch())
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["coordination"][0]["assignments"], {"cart.py": ["s1"], "receipt.py": ["s2"]})
        self.assertEqual(len(report["regression"]["before"]["failures"]), 3)
        self.assertTrue(report["confirmation"]["passed"])
        self.assertEqual(len(report["confirmation"]["ids"]), 5)
        self.assertIn("--- /dev/null\n+++ b/test_originmind_regression.py", report["patch"])
        self.assertEqual(snapshot(self.root), original)
        request = json.loads(self.send.call_args.args[1])
        self.assertTrue(request["text"]["format"]["strict"])
        self.assertNotIn("assertEqual", request["input"])
        self.assertEqual(self.client.meter.requests, 1)

    def test_competing_edits_use_original_tests_to_pick_winner(self):
        report = project(self.root, issue=ISSUE, coordinated=True, propose=propose, run=True)
        record = report["coordination"][0]
        self.assertEqual(len(record["conflicts"]), 1)
        self.assertEqual(record["trials"], [1, 2])
        self.assertEqual(record["winner"], 2)
        self.assertEqual([trial["accepted"] for trial in report["trials"]], [False, True])
        self.assertIn("total >= 50", report["patch"])
        self.assertNotIn(">= 49", report["patch"])

    def test_ambiguous_passing_combinations_are_withheld(self):
        plan = batch()
        plan["edits"].append(dict(site="s1", expression="0 if total > 49 else 5"))
        report = self.run_batch(plan)
        self.assertEqual(report["status"], "ambiguous")
        self.assertIsNone(report["coordination"][0]["winner"])
        self.assertNotIn("confirmation", report)
        self.assertFalse(report["patch"])

    def test_equivalent_duplicates_run_once(self):
        plan = batch()
        plan["edits"].append(dict(site="s1", expression="0 if (total>=50) else 5"))
        report = self.run_batch(plan)
        self.assertEqual(report["coordination"][0]["duplicates"], 1)
        self.assertEqual(len(report["trials"]), 1)

    def test_same_file_edits_keep_original_offsets(self):
        (self.root / "cart.py").write_text(
            "def shipping(total):\n    adjusted = total + 1; return 0 if adjusted > 50 else 5\n")

        def plan(goal, packet):
            replacements = {"total + 1": "total + 0", "0 if adjusted > 50 else 5": "0 if adjusted >= 50 else 5",
                            "total if total > 50 else total + 5": "total if total >= 50 else total + 5"}
            return dict(diagnosis="Align both boundaries.", checks=[],
                        edits=[dict(site=k, expression=replacements[v["expression"]])
                               for k, v in packet["sites"].items()])

        result = project(self.root, issue=ISSUE, coordinated=True, run=True, propose=plan)
        self.assertEqual(result["status"], "review")
        self.assertIn("adjusted = total + 0; return 0 if adjusted >= 50 else 5", result["patch"])
        self.assertEqual(len(result["trials"][0]["expressions"]), 3)

    def test_failed_bundle_retries_with_combined_evidence(self):
        wrong = batch()
        wrong["edits"][1]["expression"] = "total if total >= 49 else total + 5"
        report = self.run_batch(wrong, batch())
        self.assertEqual(report["status"], "review")
        packet = json.loads(json.loads(self.send.call_args_list[1].args[1])["input"])
        self.assertEqual(set(packet["previous"]), {"s1", "s2"})
        self.assertTrue(any("test_below" in failure for failure in packet["failures"]))
        self.assertEqual(len(report["trials"]), 2)

    def test_stalled_batch_never_leaks_partial_patch(self):
        wrong = batch()
        wrong["edits"][0]["expression"] = "0 if total >= 49 else 5"
        report = self.run_batch(wrong, wrong, batch())
        self.assertEqual(self.client.meter.requests, 2)
        self.assertEqual(report["status"], "rejected")
        self.assertFalse(report["patch"])

    def test_regression_must_fail_before_and_pass_after(self):
        for argument, expected in ((49, 5), (50, 2)):
            plan = batch()
            plan["checks"][0].update(argument=argument, expected=expected)
            result = self.run_batch(plan)
            self.assertEqual(result["status"], "rejected")
            self.assertFalse(result["patch"])

    def test_invalid_assignments_are_rejected_before_trial(self):
        invalid = []
        for edit in (dict(site="../test_checkout.py", expression="total + 3"),
                     dict(site="s1", expression="print(total)"),
                     dict(site="s1", expression="total + 1", command="extra")):
            proposal = batch()
            proposal["edits"][0] = edit
            invalid.append(proposal)
        invalid.append(dict(batch(), edits=batch()["edits"][:1]))
        invalid.append(dict(batch(), checks=[dict(site="s1", argument="untrusted", expected=0)]))
        invalid.append(dict(batch(), edits=batch()["edits"] + [
            dict(site="s1", expression=f"total + {i}") for i in range(4)]))
        for proposal in invalid:
            with self.subTest(proposal=proposal), patch("app.project.run_tests",
                    return_value=dict(passed=False, failures=["test_checkout.fail"])) as run:
                with self.assertRaises(ModelError):
                    self.run_batch(proposal)
                run.assert_called_once()

    def test_existing_test_file_is_never_replaced(self):
        path = self.root / coordinate.TEST
        path.write_text("# Existing checks\n")
        with self.assertRaises(ModelError):
            self.run_batch(batch())
        self.assertEqual(path.read_text(), "# Existing checks\n")

    def test_preview_and_cli_route_to_coordinator(self):
        with patch("app.project.load_key", side_effect=AssertionError), redirect_stdout(StringIO()) as out:
            self.assertEqual(main([*self.args, "--json"]), 0)
            self.assertEqual(len(json.loads(out.getvalue())["context"]["sites"]), 2)
        self.send.return_value = response(batch())
        with patch("app.project.load_key", return_value="test-only"), \
                patch("app.project.coordinate.Coordinator", return_value=self.client), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            self.assertEqual(main([*self.args, "--share-source"]), 0)
            self.assertIn("Confirmation: 5 tests", out.getvalue())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main([str(self.root), "--coordinate"])

    def test_no_request_for_one_relevant_file(self):
        (self.root / "receipt.py").write_text("def charge(total):\n    return 55\n")
        report = project(self.root, issue=ISSUE, run=True, coordinated=True,
                         propose=Mock(side_effect=AssertionError))
        self.assertEqual(report["status"], "unsupported")
