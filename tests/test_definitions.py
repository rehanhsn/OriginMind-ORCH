"""Test a scripted writer, the provider contract and real project test runs."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import definitions
from app.project import main, project
from app.project_files import snapshot
from app.usage import Meter, ModelError
from examples.packing import BOX_COUNT, FEATURE, MODULE, SOURCE, create, propose
from tests.test_models import response


WITH_IMPORT = "from math import ceil\n\n" + SOURCE + "\n\ndef round_up(value):\n    return ceil(value)\n"
ROUNDED_DOWN = SOURCE.replace(BOX_COUNT, "units // capacity")


def reply(source):
    return dict(summary="Pack boxes.", source=source)


class FeatureTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "shop"
        self.root.mkdir()
        create(self.root)

    def generate(self, writer=propose, **options):
        return project(self.root, feature=FEATURE, module=MODULE, run=True, propose=writer, **options)

    def test_missing_module_becomes_six_real_tests_twice(self):
        before = snapshot(self.root)
        report = self.generate()
        self.assertEqual(report["status"], "review")
        self.assertIn("(ImportError)", report["baseline"]["failures"][0])
        self.assertEqual(report["confirmation"], report["trials"][0]["result"])
        self.assertEqual(len(report["confirmation"]["ids"]), 6)
        self.assertIn("--- /dev/null\n+++ b/packing.py", report["patch"])
        for fragment in (f"+    return {BOX_COUNT}", "+def boxes(", "+class Packer:"):
            self.assertIn(fragment, report["patch"])
        self.assertEqual(snapshot(self.root), before)

    def test_existing_module_preserves_body_and_reuses_import(self):
        result = self.generate(Mock(return_value=reply(WITH_IMPORT)))
        self.assertIn("+from math import ceil", result["patch"])
        original = ('"""Shipping."""\nfrom __future__ import annotations\nfrom math import ceil\n'
                    'def existing():\n    return "local body"\n')
        (self.root / MODULE).write_text(original, encoding="utf8")
        writer = Mock(return_value=reply(WITH_IMPORT))
        report = self.generate(writer)
        self.assertEqual(report["status"], "review")
        self.assertNotIn("+from math", report["patch"])
        self.assertEqual((self.root / MODULE).read_text(encoding="utf8"), original)
        packet = writer.call_args.args[1]
        self.assertEqual(packet["defined"], ["existing"])
        self.assertEqual(packet["failures"], report["baseline"]["failures"])
        self.assertNotIn("local body", str(packet))
        self.assertNotIn("assertEqual", str(packet))

    def test_preview_and_healthy_suite_never_load_key(self):
        args = [str(self.root), "--feature", FEATURE, "--module", MODULE, "--json"]
        with patch("app.project.load_key") as load:
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(args), 0)
            self.assertNotIn("baseline", json.loads(out.getvalue()))
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(args + ["--run"]), 0)
            data = json.loads(out.getvalue())
            self.assertEqual(data["context"]["module"], MODULE)
            self.assertEqual(data["status"], "preview")
            (self.root / MODULE).write_text(SOURCE, encoding="utf8")
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(args + ["--run", "--share-source"]), 0)
            self.assertEqual(json.loads(out.getvalue())["status"], "passed")
            load.assert_not_called()

    def test_provider_retries_with_failed_ids_and_previous_proposal(self):
        send = Mock(side_effect=[response(reply(ROUNDED_DOWN)), response(reply(SOURCE))])
        writer = definitions.FeatureWriter("test-only", meter=Meter(self.root.parent / "usage.db"), send=send)
        report = self.generate(writer.propose, attempts=3)
        self.assertEqual(send.call_count, 2)
        self.assertIn("test_round_up", str(send.call_args))
        self.assertIn("test_large_integer_counts", str(send.call_args))
        self.assertIn("return units // capacity", str(send.call_args))
        self.assertEqual([trial["accepted"] for trial in report["trials"]], [False, True])
        self.assertNotIn("return units // capacity\n", report["patch"])
        self.assertFalse((self.root / MODULE).exists())

    def test_repeated_failure_and_declined_request_stop_early(self):
        for source, calls in [("", 1), (ROUNDED_DOWN, 2)]:
            writer = Mock(return_value=reply(source))
            report = self.generate(writer, attempts=3)
            self.assertEqual(writer.call_count, calls)
            self.assertEqual(report["status"], "rejected")
            self.assertEqual(report["patch"], "")

    def test_confirmation_cannot_drop_a_test(self):
        baseline = dict(ids=["test_one", "test_two"], passed=False, failures=["test_one"], skipped=[])
        passed = dict(baseline, passed=True, failures=[])
        with patch("app.project.run_tests", side_effect=[baseline, passed, dict(passed, ids=["test_two"])]):
            report = self.generate()
        self.assertTrue(report["trials"][0]["accepted"])
        self.assertEqual(report["patch"], "")

    def test_only_source_modules_in_existing_directories(self):
        (self.root / "tests").mkdir()
        for name in (None, "../a.py", "abs/a.py", "/a.py", "test_x.py", "tests/a.py",
                     "math.py", "setup.py", "__init__.py", "NUL.py", ".hidden.py", "a.json"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                project(self.root, feature=FEATURE, module=name)
        for extra in (dict(issue="fix"), dict(edits=[(MODULE, "a", "b")]), dict(coordinated=True)):
            with self.assertRaises(ValueError):
                project(self.root, feature=FEATURE, module=MODULE, **extra)


class ReviewTests(unittest.TestCase):
    def test_insert_after_future_with_annotated_function_and_bare_raise(self):
        original = '"""Existing module."""\nfrom __future__ import annotations\n\nRATE = 1\n'
        source = ('import math\ndef rounded(value: float) -> int:\n    """Round up."""\n'
                  '    if value < 0:\n        raise ValueError\n    return math.ceil(value)')
        plan = definitions.validate(FEATURE, reply(source), original)
        text = definitions.stage(FEATURE, original, MODULE, plan)[MODULE].decode()
        self.assertIn("import annotations\nimport math\n\nRATE = 1", text)
        self.assertIn("return math.ceil(value)", text)

    def test_reject_untrusted_syntax_and_calls_before_running(self):
        for source in (
            "def invalid(:", "print('hello')", "import os\n" + SOURCE,
            "from math import factorial\ndef f(): return factorial(5)",
            "def f(): return open('file')", "def f(x): return x.__class__",
            "def f(callback): return callback()", "def f(x=1): return x",
            "@print\ndef f(): return 1", "def f():\n    while True: pass",
            "class C(object):\n    def f(self): return 1",
            "class C:\n    def __del__(self): return 1",
            "class C:\n    def f(self): return self.unknown()",
            "def f(): return 1\ndef f(): return 2",
            "import math\ndef f(): math.ceil = 1",
        ):
            with self.subTest(source=source), self.assertRaises(ModelError):
                definitions.validate(FEATURE, reply(source), "")

    def test_existing_bindings_cannot_be_overwritten_or_mistaken_for_imports(self):
        for original in ("boxes = 1", "class Packer: pass", "def boxes(): pass",
                         "from math import ceil\nceil = 2", "from math import ceil\nimport os as ceil"):
            with self.subTest(original=original), self.assertRaises(ModelError):
                definitions.validate(FEATURE, reply(WITH_IMPORT), original)

    def test_only_import_failures_may_expand_into_matching_active_tests(self):
        missing = "unittest.loader._FailedTest.test_packing"
        before = dict(ids=[missing, "existing"], failures=[missing + " (ImportError)"], skipped=[])
        after = dict(ids=["existing", "test_packing.C.test_one"], passed=True, skipped=[])
        self.assertTrue(definitions.verify(FEATURE, before, after))
        for changes in (dict(ids=["existing"]), dict(ids=["existing", "test_other.C.test_one"]),
                        dict(ids=["test_packing.C.test_one"]), dict(skipped=["existing"]), dict(passed=False)):
            self.assertFalse(definitions.verify(FEATURE, before, dict(after, **changes)))
        before["failures"] = [missing + " (SyntaxError)"]
        self.assertFalse(definitions.verify(FEATURE, before, after))
