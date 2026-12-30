"""One review decision for a connected set of Python modules."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import feature
from app.project import main, project
from app.project_files import snapshot
from app.usage import Meter, ModelError
from examples.shipping import BOX_COUNT, FEATURE, MODULES, PACKING, ROUNDED_DOWN_PACKING, SHIPPING, create, propose
from tests.test_models import response


def proposal(parts):
    return dict(summary="Connect the modules.",
                files=[dict(module=path, source=source) for path, source in parts])


class ConnectedTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "store"
        self.root.mkdir()
        create(self.root)
        self.args = [str(self.root), "--feature", FEATURE, "--module", "packing.py",
                     "--module", "shipping.py", "--run", "--json"]

    def generate(self, writer=propose, modules=MODULES, attempts=1):
        return project(self.root, feature=FEATURE, module=modules, run=True,
                       propose=writer, attempts=attempts)

    def test_real_tests_in_both_copies_and_only_one_combined_diff(self):
        before = snapshot(self.root)
        report = self.generate()
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["dependencies"], [{"packing.py": [], "shipping.py": ["packing.py"]}])
        self.assertEqual(list(report["dependencies"][0]), list(MODULES))
        self.assertIn("(ImportError)", report["baseline"]["failures"][0])
        self.assertEqual(len(report["confirmation"]["ids"]), 5)
        self.assertEqual(report["confirmation"], report["trials"][0]["result"])
        self.assertEqual(report["confirmation"]["called"], list(MODULES))
        self.assertEqual(report["patch"].count("--- /dev/null"), 2)
        self.assertNotIn("test_shipping.py", report["patch"])
        self.assertEqual(snapshot(self.root), before)

    def test_shipping_quote_keeps_integer_precision(self):
        test = self.root / "test_shipping.py"
        with test.open("a", encoding="utf8") as file:
            file.write(
                "\n    def test_large_order(self):\n"
                "        self.assertEqual(Shipping(1, 1).fee(2**53 + 1), 2**53 + 1)\n"
                "        self.assertEqual(Shipping(3, 7).fee(3 * 2**53 + 1), 7 * (2**53 + 1))\n"
                "        self.assertEqual(Shipping(3, 7).fee(3 * 2**53), 7 * 2**53)\n"
            )
        before = snapshot(self.root)
        report = self.generate()
        self.assertEqual(report["status"], "review", report["trials"])
        self.assertEqual(len(report["confirmation"]["ids"]), 6)
        self.assertEqual(snapshot(self.root), before)

    def test_preview_excludes_bodies_and_healthy_suite_avoids_provider(self):
        (self.root / "packing.py").write_text("def existing(): return 'private body'\n", encoding="utf8")
        with patch("app.project.load_key") as load:
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(self.args), 0)
            packet = json.loads(out.getvalue())["context"]
            self.assertEqual(packet["modules"][0]["defined"], ["existing"])
            self.assertNotIn("private body", str(packet))
            self.assertNotIn("assertEqual", str(packet))
            for name, source in zip(MODULES, [PACKING, SHIPPING]):
                (self.root / name).write_text(source, encoding="utf8")
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(self.args + ["--share-source"]), 0)
            self.assertEqual(json.loads(out.getvalue())["status"], "passed")
            load.assert_not_called()

    def test_cli_uses_one_structured_request_for_two_editors(self):
        send = Mock(return_value=response(propose(None, None)))
        client = feature.FeatureWriter("test-only", meter=Meter(self.root.parent / "usage.db"), send=send)
        with patch("app.project.load_key", return_value="test-only"), \
                patch("app.feature.FeatureWriter", return_value=client), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()):
            self.assertEqual(main(self.args + ["--share-source"]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "review")
        self.assertEqual(send.call_count, 1)
        body = json.loads(send.call_args.args[1])
        self.assertEqual(body["text"]["format"]["name"], "connected_feature")
        self.assertFalse(body["store"])
        self.assertEqual([m["module"] for m in json.loads(body["input"])["modules"]], list(MODULES))

    def test_existing_package_and_new_file_under_src(self):
        package = self.root / "src" / "shop"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text("", encoding="utf8")
        original = "from __future__ import annotations\nfrom math import ceil\n\ndef old(): return 7\n"
        (package / "packing.py").write_text(original, encoding="utf8")
        test = self.root / "test_shipping.py"
        test.write_text(test.read_text().replace("from shipping", "from shop.shipping"), encoding="utf8")
        paths = ["src/shop/" + name for name in MODULES]
        packing = "from math import ceil\n\n" + PACKING.replace(BOX_COUNT, f"ceil({BOX_COUNT})")
        writer = Mock(return_value=proposal(zip(paths, [packing, SHIPPING.replace("from packing", "from shop.packing")])))
        before = snapshot(self.root)
        report = self.generate(writer, paths)
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["confirmation"]["called"], paths)
        self.assertNotIn("+from math import ceil", report["patch"])
        self.assertIn("--- a/src/shop/packing.py", report["patch"])
        self.assertEqual(snapshot(self.root), before)

    def test_four_modules_one_dependency_chain(self):
        paths = ["a.py", "b.py", "c.py", "shipping.py"]
        parts = [("a.py", PACKING), ("b.py", "from a import boxes\ndef count(n, c): return boxes(n, c)"),
                 ("c.py", "from b import count\ndef total(n, c): return count(n, c)"),
                 ("shipping.py", SHIPPING.replace("packing", "c").replace("boxes", "total"))]
        report = self.generate(Mock(return_value=proposal(reversed(parts))), paths)
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["confirmation"]["called"], paths)

    def test_unused_generated_function_in_an_existing_file_vetoes_passing_suite(self):
        (self.root / "packing.py").write_text("def existing(): return 1\n", encoding="utf8")
        (self.root / "test_shipping.py").write_text(
            "import unittest\nfrom shipping import Shipping\nfrom packing import existing\n"
            "class Test(unittest.TestCase):\n    def test_construct(self):\n"
            "        self.assertEqual(Shipping(6, 4).rate, 4)\n        self.assertEqual(existing(), 1)\n",
            encoding="utf8")
        report = self.generate()
        trial = report["trials"][0]
        self.assertTrue(trial["result"]["passed"])
        self.assertEqual(trial["result"]["unused"], ["packing.py"])
        self.assertFalse(trial["accepted"])
        self.assertEqual(report["patch"], "")
        self.assertNotIn("confirmation", report)

    def test_retries_replace_the_entire_proposal_and_stop_on_repeat(self):
        wrong = proposal(zip(MODULES, [ROUNDED_DOWN_PACKING, SHIPPING]))
        for second, status in [(propose(None, None), "review"), (wrong, "rejected")]:
            with self.subTest(status=status):
                writer = Mock(side_effect=[wrong, second])
                report = self.generate(writer, attempts=3)
                self.assertEqual(writer.call_count, 2)
                packet = writer.call_args.args[1]
                self.assertIn("test_partial_box", str(packet["failures"]))
                self.assertIn("return units // capacity\n", packet["previous"]["packing.py"])
                self.assertEqual(report["status"], status)
                self.assertNotIn("return units // capacity\n", report["patch"])
                self.assertEqual(len(report["trials"]), 2 if status == "review" else 1)

    def test_decline_stops_without_trial(self):
        report = self.generate(Mock(return_value=proposal([])))
        self.assertEqual(report["trials"], [])
        self.assertEqual(report["patch"], "")

    def test_failed_confirmation_or_lost_evidence_blocks_patch(self):
        base = dict(passed=False, ids=["test"], failures=["test (AssertionError)"], skipped=[])
        success = dict(base, passed=True, failures=[], called=list(MODULES), unused=[])
        for changes in [dict(passed=False), dict(called=["shipping.py"], unused=["packing.py"])]:
            with patch("app.project.run_tests", side_effect=[base, success, dict(success, **changes)]):
                report = self.generate()
            self.assertEqual(report["status"], "rejected")
            self.assertFalse(report["patch"])
        with patch("app.project.run_tests", side_effect=[base, dict(base, passed=True)]):
            with self.assertRaisesRegex(ValueError, "evidence"):
                self.generate()

    def test_bad_targets_are_rejected_before_discovery_or_model_calls(self):
        (self.root / "src").mkdir()
        paths = [(), ("a.py", "A.py"), ("a.py", "src/a.py"), ("a.py", "../b.py"),
                 ("a.py", "test_b.py"), ("a.py", "math.py"), ("a.py", "a.py"),
                 ("a.py", "b.py", "c.py", "d.py", "e.py")]
        with patch("app.project.run_tests") as tester:
            for names in paths:
                with self.subTest(names=names), self.assertRaises(ValueError):
                    self.generate(modules=names)
            tester.assert_not_called()

    def test_bad_plans_never_reach_the_editors(self):
        good = ("packing.py", PACKING)
        other = ("shipping.py", SHIPPING)
        bad = [
            [good], [good, good], [good, ("test_shipping.py", SHIPPING)],
            [good, ("shipping.py", "def extra(): return 1")],
            [good, ("shipping.py", SHIPPING.replace("boxes", "missing"))],
            [good, ("shipping.py", SHIPPING.replace("units, self.capacity", "units"))],
            [good, ("shipping.py", SHIPPING.replace("from packing", "from elsewhere"))],
            [good, ("shipping.py", SHIPPING + "\nimport os")],
            [good, ("shipping.py", SHIPPING + "\nprint(1)")],
            [("packing.py", "from shipping import Shipping\ndef boxes(n, c): return Shipping(n, c)"), other],
            [("packing.py", "def boxes(n, c): return open(n)"), other],
        ]
        with patch("app.definitions.stage") as stage, patch("app.project.run_tests", return_value={
                "passed": False, "failures": ["test (ImportError)"]}) as tester:
            for parts in bad:
                with self.subTest(parts=parts), self.assertRaises(ModelError):
                    self.generate(Mock(return_value=proposal(parts)))
            stage.assert_not_called()
            self.assertEqual(tester.call_count, len(bad))
