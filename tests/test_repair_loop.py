"""The implementation can change. Its independent cases cannot."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import challenge, feature
from app.project import main, project
from app.project_files import run_tests, snapshot
from app.usage import Meter, ModelError
from examples.edges import CONTRACT, TARGET, cases, create
from examples.repair import first_draft
from examples.shipping import BOX_COUNT, FEATURE, MODULES, PACKING, ROUNDED_DOWN_PACKING, propose
from tests.test_models import response


EDGE_FILE = "test_packing_boxes_edges.py"


class RepairLoopTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "store"
        self.root.mkdir()
        create(self.root, implemented=False)
        self.generate = Mock(side_effect=cases)

    def repair(self, writer, attempts=2):
        return project(self.root, feature=FEATURE, module=MODULES, propose=writer,
                       challenge=TARGET, contract=CONTRACT, generate=self.generate,
                       run=True, attempts=attempts)

    def test_identical_test_bytes_for_failed_trial_repair_mutations_and_confirmation(self):
        original = snapshot(self.root)
        observed = []

        def record(goal, files, *args):
            self.assertEqual(files["test_quotes.py"], original["test_quotes.py"])
            if EDGE_FILE in files:
                observed.append(files[EDGE_FILE])
            return run_tests(goal, files, *args)

        writer = Mock(side_effect=[first_draft(None, None), propose(None, None)])
        with patch("app.project.run_tests", side_effect=record):
            report = self.repair(writer, attempts=3)
        self.assertEqual(self.generate.call_count, 1)
        self.assertEqual(writer.call_count, 2)
        self.assertGreaterEqual(len(observed), 4)
        self.assertEqual(set(observed), {report["challenge"]["source"].encode()})
        self.assertEqual(snapshot(self.root), original)
        first, second = report["trials"]
        self.assertTrue(first["result"]["passed"])
        self.assertFalse(first["accepted"])
        self.assertEqual(first["verdict"], "disagreement")
        self.assertTrue(second["accepted"])
        self.assertEqual(second["checks"]["ids"], first["checks"]["ids"])
        self.assertEqual(second["checks"]["ids"], report["confirmation"]["ids"])
        self.assertEqual(report["confirmation"]["called"], list(MODULES))
        self.assertEqual(report["status"], "review")
        self.assertIn(f"return {BOX_COUNT}", report["patch"])
        self.assertNotIn("return units // capacity\n", report["patch"])
        self.assertNotIn("test_quotes.py", report["patch"])
        packet = writer.call_args.args[1]
        self.assertEqual(packet["repair"]["failed_cases"], [dict(args=[13, 6], expected=3)])
        self.assertEqual(packet["repair"]["contract"], CONTRACT)
        self.assertNotIn("assertEqual", str(packet))
        self.assertNotIn("assertRaises", str(packet))

    def test_single_module_uses_the_same_locked_cases(self):
        test = self.root / "test_quotes.py"
        test.write_text("import unittest\nfrom packing import boxes\n"
                        "class Test(unittest.TestCase):\n"
                        "    def test_full(self): self.assertEqual(boxes(12, 6), 2)\n", encoding="utf8")
        writer = Mock(side_effect=[dict(summary="First", source=ROUNDED_DOWN_PACKING),
                                   dict(summary="Repair", source=PACKING)])
        report = project(self.root, feature="Add boxes(units, capacity)", module="packing.py",
                         run=True, propose=writer, attempts=2, challenge=TARGET,
                         contract=CONTRACT, generate=self.generate)
        self.assertEqual(report["status"], "review")
        self.assertEqual(self.generate.call_count, 1)
        self.assertEqual(writer.call_args.args[1]["repair"]["function"], "boxes")
        self.assertEqual(len(report["confirmation"]["ids"]), 5)

    def test_repeated_code_stops_even_with_budget_left(self):
        writer = Mock(side_effect=first_draft)
        report = self.repair(writer, attempts=3)
        self.assertEqual(writer.call_count, 2)
        self.assertEqual(self.generate.call_count, 1)
        self.assertEqual(len(report["trials"]), 1)
        self.assertEqual(report["status"], "rejected")
        self.assertFalse(report["patch"])

    def test_exhaustion_never_accepts_last_failing_draft(self):
        second = first_draft(None, None)
        second["files"][1]["source"] = second["files"][1]["source"].replace(
            "return units // capacity", "return 0 + units // capacity")
        writer = Mock(side_effect=[first_draft(None, None), second])
        report = self.repair(writer)
        self.assertEqual([t["accepted"] for t in report["trials"]], [False, False])
        self.assertEqual(self.generate.call_count, 1)
        self.assertFalse(report["patch"])
        self.assertNotIn("confirmation", report)

    def test_writer_cannot_replace_the_test_file(self):
        second = propose(None, None)
        second["files"][0] = dict(module=EDGE_FILE, source="def skip(): return 1")
        writer = Mock(side_effect=[first_draft(None, None), second])
        before = snapshot(self.root)
        with self.assertRaises(ModelError):
            self.repair(writer)
        self.assertEqual(snapshot(self.root), before)
        self.assertEqual(self.generate.call_count, 1)

    def test_new_parameter_names_do_not_trigger_a_new_test_request(self):
        second = propose(None, None)
        second["files"][1]["source"] = PACKING.replace("units", "quantity")
        report = self.repair(Mock(side_effect=[first_draft(None, None), second]))
        self.assertEqual(report["challenge"]["verdict"], "changed signature")
        self.assertEqual(self.generate.call_count, 1)
        self.assertFalse(report["patch"])

    def test_losing_a_previously_blocked_test_vetoes_repair(self):
        def remove_test(goal, files, *args):
            result = run_tests(goal, files, *args)
            if BOX_COUNT.encode() in files.get("packing.py", b""):
                result["ids"].pop()
            return result

        with patch("app.project.run_tests", side_effect=remove_test):
            report = self.repair(Mock(side_effect=[first_draft(None, None), propose(None, None)]))
        self.assertEqual(report["challenge"]["verdict"], "changed discovery")
        self.assertFalse(report["patch"])

    def test_cases_without_detected_fault_do_not_prompt_rewrites(self):
        self.generate = Mock(return_value=dict(cases=[dict(args=[6, 6], expected=1)]))
        writer = Mock(side_effect=propose)
        report = self.repair(writer, attempts=3)
        self.assertEqual(writer.call_count, 1)
        self.assertEqual(report["challenge"]["verdict"], "no demonstrated gain")
        self.assertFalse(report["patch"])

    def test_failure_outside_generated_cases_stops_the_loop(self):
        evidence = dict(verdict="disagreement", ids=["edge"], cases=[],
                        result=dict(failures=["edge (AssertionError)", "old (AssertionError)"]))
        self.assertIsNone(challenge.feedback(evidence))

    def test_cli_returns_to_code_writer_with_one_shared_budget(self):
        meter = Meter(self.root.parent / "usage.db")
        send = Mock(side_effect=[response(first_draft(None, None)), response(cases(None, None)),
                                 response(propose(None, None))])
        code = feature.FeatureWriter("test-only", meter=meter, send=send)
        tests = challenge.TestWriter("test-only", meter=meter, send=send)
        args = [str(self.root), "--run", "--feature", FEATURE, "--module", MODULES[0],
                "--module", MODULES[1], "--challenge", TARGET, "--contract", CONTRACT,
                "--share-source", "--attempts", "2", "--json"]
        with patch("app.project.load_key", return_value="test-only"), \
                patch("app.feature.FeatureWriter", return_value=code), \
                patch("app.challenge.TestWriter", return_value=tests) as test_writer, \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            self.assertEqual(main(args), 0)
        test_writer.assert_called_once_with("test-only", meter=meter)
        self.assertEqual(json.loads(out.getvalue())["status"], "review")
        requests = [json.loads(call.args[1]) for call in send.call_args_list]
        self.assertEqual([r["text"]["format"]["name"] for r in requests],
                         ["connected_feature", "edge_cases", "connected_feature"])
        self.assertIn("repair", json.loads(requests[-1]["input"]))
        self.assertIn("API requests: 3", err.getvalue())
