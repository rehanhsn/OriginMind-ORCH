"""Exercise the challenge gate without network requests or paid usage."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import challenge
from app.project import main, project
from app.project_files import snapshot
from app.usage import Meter, ModelError
from examples.edges import CONTRACT, TARGET, cases, create
from examples.shipping import BOX_COUNT, FEATURE, MODULES, ROUNDED_DOWN_PACKING, propose
from tests.test_models import response


TEST = "test_packing_boxes_edges.py"


class ChallengeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "shop"
        self.root.mkdir()
        self.args = [str(self.root), "--challenge", TARGET, "--contract", CONTRACT, "--run", "--json"]

    def assess(self, writer=cases, **options):
        return project(self.root, challenge=TARGET, contract=CONTRACT, run=True, generate=writer, **options)

    def test_contract_only_writer_catches_gap_and_returns_only_tests(self):
        create(self.root)
        before = snapshot(self.root)
        writer = Mock(side_effect=cases)
        report = self.assess(writer)
        writer.assert_called_once_with(CONTRACT, dict(contract=CONTRACT, function="boxes",
                                                    parameters=["units", "capacity"]))
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["trials"], [])
        evidence = report["challenge"]
        self.assertEqual([r["status"] for r in evidence["faults"]], ["already caught", "newly caught"])
        self.assertEqual(evidence["faults"][1]["caught_by"], [evidence["ids"][2]])
        self.assertEqual(report["confirmation"], evidence["result"])
        self.assertEqual(len(report["confirmation"]["ids"]), 6)
        self.assertEqual(report["patch"].count("+++ b/"), 1)
        self.assertIn("+++ b/" + TEST, report["patch"])
        self.assertIn("self.assertRaises(ValueError)", report["patch"])
        self.assertEqual(snapshot(self.root), before)

    def test_generated_feature_and_tests_earn_one_patch(self):
        create(self.root, implemented=False)
        report = self.assess(feature=FEATURE, module=MODULES, propose=propose)
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["confirmation"]["called"], list(MODULES))
        self.assertEqual(len(report["confirmation"]["ids"]), 6)
        self.assertEqual(report["patch"].count("+++ b/"), 3)
        self.assertIn(f"+    return {BOX_COUNT}", report["patch"])
        self.assertNotIn("units // capacity - bool(units % capacity)", report["patch"])
        self.assertEqual(list(snapshot(self.root)), ["test_quotes.py"])

    def test_wrong_code_passing_old_tests_loses_approval(self):
        create(self.root, implemented=False)
        reply = propose(None, None)
        reply["files"][1]["source"] = ROUNDED_DOWN_PACKING
        report = self.assess(feature=FEATURE, module=MODULES, propose=Mock(return_value=reply))
        self.assertTrue(report["trials"][0]["result"]["passed"])
        self.assertEqual(report["challenge"]["verdict"], "disagreement")
        self.assertIn("test_case_3", report["challenge"]["result"]["failures"][0])
        self.assertFalse(report["patch"])
        self.assertNotIn("confirmation", report)

    def test_passing_cases_that_miss_the_fault_are_insufficient(self):
        create(self.root)
        reply = dict(cases=[dict(args=[12, 6], expected=2)])
        report = self.assess(Mock(return_value=reply))
        evidence = report["challenge"]
        self.assertTrue(evidence["result"]["passed"])
        self.assertEqual(evidence["faults"][-1]["status"], "survived")
        self.assertEqual(evidence["verdict"], "no demonstrated gain")
        self.assertFalse(report["patch"])

    def test_preview_and_failing_baseline_do_not_load_key(self):
        create(self.root)
        with patch("app.project.load_key") as key:
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(self.args), 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report["status"], "preview")
            self.assertEqual(set(report["context"]), {"contract", "function", "parameters"})
            (self.root / "packing.py").write_text("def boxes(n, c): return 7\n", encoding="utf8")
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(self.args + ["--share-source"]), 1)
            self.assertEqual(json.loads(out.getvalue())["status"], "failed")
            key.assert_not_called()

    def test_one_provider_request_no_code_or_assertions_in_packet(self):
        create(self.root)
        send = Mock(return_value=response(cases(None, None)))
        client = challenge.TestWriter("test-only", meter=Meter(self.root.parent / "usage.db"), send=send)
        with patch("app.project.load_key", return_value="test-only"), \
                patch("app.challenge.TestWriter", return_value=client), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            self.assertEqual(main(self.args + ["--share-source"]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "review")
        self.assertEqual(send.call_count, 1)
        request = json.loads(send.call_args.args[1])
        self.assertFalse(request["store"])
        self.assertEqual(request["text"]["format"]["name"], "edge_cases")
        self.assertNotIn("ceil", request["input"])
        self.assertNotIn("assertEqual", request["input"])

    def test_unsafe_paths_existing_test_and_missing_contract_stop_before_execution(self):
        create(self.root)
        with patch("app.project.run_tests") as tester:
            for target, contract in [("../packing.py:boxes", CONTRACT), ("packing.py:boxes()", CONTRACT),
                                     ("test_quotes.py:test", CONTRACT), (TARGET, None),
                                     ("unknown.py:f", CONTRACT), (TARGET, "line\nbreak")]:
                with self.subTest(target=target), self.assertRaises(ValueError):
                    project(self.root, challenge=target, contract=contract, run=True, generate=cases)
            (self.root / TEST).write_text("# owned by project\n", encoding="utf8")
            with self.assertRaises(ValueError):
                self.assess()
            tester.assert_not_called()

    def test_no_execution_of_arbitrary_model_text_or_duplicate_cases(self):
        spec = dict(path="packing.py", function="boxes", test=TEST)
        packet = dict(parameters=["n", "c"])
        good = dict(args=[3, 2], expected=2)
        for invalid in ([good, good], [good] * 7, [dict(good, expected=True)],
                        [dict(good, args=[1])], [dict(good, args=[True, 2])],
                        [dict(good, expected=10001)], [dict(good, args=["print(1)", 2])],
                        [dict(good, code="print(1)")], [dict(good, expected="RuntimeError")]):
            with self.subTest(invalid=invalid), self.assertRaises(ModelError):
                challenge.render(CONTRACT, spec, packet, dict(cases=invalid))
        self.assertIsNone(challenge.render(CONTRACT, spec, packet, dict(cases=[])))

    def test_mutations_are_local_bounded_and_preserve_multibyte_text(self):
        source = ("def untouched(a): return a + 1\n\ndef amount(a, b):\n"
                  "    if a >= 0:\n        note = 'é'; return a + b\n    return a - b + 2\n").encode()
        variants = challenge.faults("check", dict(function="amount", path="fee.py"), source)
        self.assertEqual(len(variants), 3)
        for label, data in variants:
            self.assertTrue(data.startswith(b"def untouched(a): return a + 1"))
            self.assertIn("note = 'é'".encode(), data)
            self.assertNotEqual(source, data)

    def test_changed_test_discovery_or_exclusions_cannot_prove_a_gap(self):
        create(self.root)
        base = dict(passed=True, ids=["existing"], skipped=[], failures=[])
        with patch("app.project.run_tests", side_effect=[base, base]):
            report = self.assess()
        self.assertEqual(report["challenge"]["verdict"], "changed discovery")
        self.assertFalse(report["patch"])
        self.assertFalse(challenge.compare(base, dict(base, skipped=["existing"])))

    def test_lost_test_in_confirmation_blocks_patch(self):
        create(self.root)
        from app.project_files import run_tests

        def altered_run(*args):
            result = run_tests(*args)
            if TEST in args[1] and args[1]["packing.py"] == original:
                runs.append(True)
                if len(runs) == 2:
                    result["ids"].pop()
            return result

        original = snapshot(self.root)["packing.py"]
        runs = []
        with patch("app.project.run_tests", side_effect=altered_run):
            report = self.assess()
        self.assertEqual(report["challenge"]["verdict"], "gap detected")
        self.assertIn("confirmation", report)
        self.assertFalse(report["patch"])
