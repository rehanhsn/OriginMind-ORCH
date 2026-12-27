"""Scripted Responses API replies against actual temporary Python projects."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import bug
from app.project import main, project
from app.project_files import snapshot
from app.usage import Meter, ModelError
from examples.diagnose import ISSUE
from examples.project import SHIPPING, create
from tests.test_models import response


def reply(expression="0 if total >= 50 else 5", site="s1"):
    return dict(site=site, diagnosis="Include the threshold.", expression=expression)


class BugTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "shop"
        self.root.mkdir()
        create(self.root)
        self.args = [str(self.root), "--bug", ISSUE, "--run"]
        self.send = Mock()
        meter = Meter(Path(temp.name) / "meter.db")
        self.client = bug.BugWriter("local-test-only", meter=meter, send=self.send)

    def repair(self, attempts=1):
        return project(self.root, issue=ISSUE, run=True, propose=self.client.propose, attempts=attempts)

    def packet(self, index=0):
        body = json.loads(self.send.call_args_list[index].args[1])
        self.assertFalse(body["store"])
        self.assertTrue(body["text"]["format"]["strict"])
        return json.loads(body["input"])

    def test_no_key_or_model_without_explicit_sharing_and_failures(self):
        with patch("app.project.load_key", side_effect=AssertionError), redirect_stdout(StringIO()) as out:
            self.assertEqual(main([*self.args, "--json"]), 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report["status"], "preview")
            self.assertEqual(report["context"]["sites"]["s1"]["function"], "fee")
            (self.root / "shipping.py").write_text(SHIPPING.replace("> 50", ">= 50"))
            self.assertEqual(main([*self.args, "--share-source"]), 0)

    def test_preview_without_run_has_no_side_effect(self):
        with patch("app.project.run_tests", side_effect=AssertionError):
            self.assertEqual(project(self.root, issue=ISSUE)["status"], "preview")
        with redirect_stderr(StringIO()):
            for args in ([str(self.root), "--bug", ISSUE, "--share-source"],
                         [*self.args, "--attempts", "2"], [*self.args, "--fix", "shipping.py:fee"]):
                with self.assertRaises(SystemExit):
                    main(args)

    def test_model_selects_site_and_verified_patch_preserves_tree(self):
        (self.root / "other.py").write_text("def size(x):\n    return x * 2\n")
        (self.root / "settings.json").write_text('{"password":"private"}')
        (self.root / "shipping.py").write_text(
            "# private comment\n" + SHIPPING + "\ndef api_key(x):\n    return x + 157\n")
        original = snapshot(self.root)
        self.send.return_value = response(reply())
        report = self.repair()
        packet = self.packet()
        self.assertEqual(len(packet["sites"]), 1)
        self.assertEqual(packet["sites"]["s1"]["file"], "shipping.py")
        for excluded in ("private", "api_key", "assertEqual", str(self.root), "other.py"):
            self.assertNotIn(excluded, json.dumps(packet))
        self.assertEqual(report["status"], "review")
        self.assertTrue(report["confirmation"]["passed"])
        self.assertEqual(report["confirmation"]["ids"], report["baseline"]["ids"])
        self.assertIn("+    return 0 if total >= 50 else 5", report["patch"])
        self.assertEqual(snapshot(self.root), original)
        self.assertEqual(self.client.meter.requests, 1)

    def test_can_generate_an_arithmetic_fix_in_a_second_site(self):
        (self.root / "shipping.py").write_text(
            "def fee(total):\n    amount = total + 1\n    return amount * 3\n")
        (self.root / "tests" / "test_shipping.py").write_text(
            "import unittest\nfrom shipping import fee\nclass Tests(unittest.TestCase):\n"
            "    def test_double(self): self.assertEqual(fee(5), 12)\n")
        self.send.return_value = response(reply("amount * 2", "s2"))
        result = project(self.root, issue="Add one to the total then double it", run=True,
                         propose=self.client.propose)
        self.assertEqual(result["status"], "review")
        self.assertIn("+    return amount * 2", result["patch"])

    def test_retry_includes_new_evidence_and_stops_on_success(self):
        wrong = "0 if total >= 49 else 5"
        self.send.side_effect = [response(reply(wrong)), response(reply())]
        report = self.repair(3)
        self.assertEqual([t["accepted"] for t in report["trials"]], [False, True])
        self.assertEqual(self.packet(1)["previous"]["expression"], wrong)
        self.assertIn("below_threshold", self.packet(1)["failures"][0])
        self.assertEqual(self.client.meter.requests, 2)

    def test_stall_and_budget_enforced(self):
        self.send.return_value = response(reply("0 if total >= 49 else 5"))
        self.assertEqual(self.repair()["status"], "rejected")
        report = self.repair(3)
        self.assertEqual(len(report["trials"]), 1)
        self.assertEqual(self.client.meter.requests, 3)
        self.assertFalse(report["patch"])

    def test_decline_and_unsupported_projects_do_not_run_proposals(self):
        self.send.return_value = response(reply("", "none"))
        report = self.repair(3)
        self.assertEqual(report["trials"], [])
        self.assertFalse(report["patch"])
        (self.root / "shipping.py").write_text("def fee(total):\n    return 5\n")
        self.assertEqual(self.repair()["status"], "unsupported")
        self.assertEqual(self.client.meter.requests, 1)

    def test_rejects_untrusted_replies(self):
        files = snapshot(self.root)
        sites = bug.locate(ISSUE, files, ["test_shipping.ShippingTests.test_at_threshold"])
        for proposal in [reply(site="../tests/test_shipping.py"), dict(reply(), command="other"),
                         reply("total + other"), reply("total.__class__"), reply("print(total)"),
                         reply("total; pass"), reply("total ** 100"), reply("total + 'string'"),
                         reply("total + 5000000"), reply("0 if total > 50 else 5"), reply(None)]:
            with self.subTest(proposal=proposal), self.assertRaises(ModelError):
                bug.validate_reply(proposal, sites)

    def test_rejected_model_code_never_runs_in_candidate(self):
        self.send.return_value = response(reply("print(total)"))
        with patch("app.project.run_tests", return_value=dict(
                passed=False, failures=["test_shipping.fail"], ids=["fail"], skipped=[])) as run:
            with self.assertRaises(ModelError):
                self.repair(3)
            self.assertEqual(run.call_count, 1)

    def test_failed_confirmation_never_releases_diff(self):
        bad = dict(passed=False, failures=["test_shipping.fail"], ids=["fail"], skipped=[])
        self.send.return_value = response(reply())
        with patch("app.project.run_tests", side_effect=[bad, dict(bad, passed=True, failures=[]), bad]):
            result = self.repair()
        self.assertEqual(result["status"], "rejected")
        self.assertFalse(result["patch"])

    def test_cli_paid_path_uses_configured_client_and_reports_failure(self):
        self.send.side_effect = ModelError("Unavailable")
        with patch("app.project.load_key", return_value="fake"), \
                patch("app.project.bug.BugWriter", return_value=self.client), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            self.assertEqual(main([*self.args, "--share-source", "--attempts", "3"]), 3)
        self.assertEqual(self.send.call_count, 1)
        self.assertIn("Unavailable", err.getvalue())
        self.assertEqual(out.getvalue(), "")
