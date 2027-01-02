"""Exercise both real provider adapters without sending any network requests."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import LiveLimits, Orchestrator, cli
from app.provider_comparison import CASES
from app.usage import Meter, ModelError
from tests.test_providers import claude, openai, response


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "ledger.db"
        self.team = Orchestrator()
        self.keys = self.start(patch("app.models.load_key", return_value="test-only"))
        self.http = self.start(patch("http.client.HTTPSConnection"))
        self.conn = self.http.return_value
        self.start(patch("app.provider_comparison.Meter",
                         side_effect=lambda budget: Meter(self.db, budget)))

    def start(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_controls_are_free_and_not_attributed_to_providers(self):
        result = self.team.compare_providers()
        self.assertEqual(result.status, "completed")
        self.assertIsNone(result.verified)
        report = result.details
        self.assertEqual(report["mode"], "offline controls")
        self.assertEqual(report["paired"], 3)
        self.assertEqual(set(report["summary"]), {"reference", "near_miss"})
        self.assertEqual(report["summary"]["reference"]["correct"], 3)
        self.assertEqual(report["summary"]["near_miss"]["correct"], 0)
        self.assertEqual(result.metrics["api_calls"], 0)
        self.keys.assert_not_called()
        self.http.assert_not_called()
        self.assertFalse(self.db.exists())

    def test_case_filter_and_full_label_grading(self):
        result = self.team.compare_providers(case="queue")
        self.assertEqual([r["case"] for r in result.details["rows"]], ["queue"])
        self.assertTrue(CASES["queue"].grade(" C\n"))
        for value in ["c", "C or B", "C.", ""]:
            self.assertFalse(CASES["queue"].grade(value))

    def test_identical_prompts_alternating_order_and_real_usage_accounting(self):
        self.conn.getresponse.side_effect = [
            openai({"draft": "HOLD"}), claude({"draft": "FILL"}),
            claude({"draft": "NEXT"}), openai({"draft": "TODAY"}),
            openai({"draft": "C"}), claude({"draft": "C"})]
        result = self.team.compare_providers(live=True)
        report = result.details
        self.assertEqual(report["paired"], 3)
        self.assertEqual(report["models"], {"openai": "gpt-6-luna", "anthropic": "claude-haiku-5-5"})
        self.assertEqual(result.metrics["api_calls"], 6)
        self.assertEqual(result.metrics["total_tokens"], 450)
        self.assertEqual(result.metrics["estimated_usd"], 0.000081)
        for provider, tokens in [("openai", 300), ("anthropic", 60)]:
            data = report["summary"][provider]
            self.assertEqual(data["accuracy"], 2 / 3)
            self.assertEqual(data["input_tokens"], tokens)
            self.assertGreaterEqual(data["mean_ms"], 0)
        hosts = [c.args[0] for c in self.http.call_args_list]
        a, b = "api.openai.com", "api.anthropic.com"
        self.assertEqual(hosts, [a, b, b, a, a, b])
        bodies = [json.loads(c.args[2]) for c in self.conn.request.call_args_list]
        for index, case in enumerate(CASES.values()):
            pair = bodies[2*index:2*index+2]
            prompts = [json.loads(p["input"] if "input" in p else p["messages"][0]["content"])
                       for p in pair]
            self.assertEqual(prompts, [{"task": case.prompt, "feedback": [], "previous": ""}] * 2)

    def test_incomplete_pair_cannot_skew_score_and_retains_charges(self):
        self.conn.getresponse.side_effect = [
            openai({"draft": "HOLD"}), claude({"draft": "HOLD"}),
            claude({"draft": "private draft"}), response(401)]
        result = self.team.compare_providers(live=True)
        report = result.details
        self.assertEqual((result.status, report["paired"]), ("failed", 1))
        self.assertEqual(report["error"]["code"], "authentication")
        self.assertEqual(len(report["rows"]), 2)
        self.assertFalse(report["rows"][-1]["paired"])
        self.assertNotIn("private draft", json.dumps(report))
        self.assertEqual(report["summary"]["anthropic"]["accuracy"], 1)
        self.assertEqual(report["summary"]["anthropic"]["input_tokens"], 40)
        self.assertEqual(report["summary"]["openai"]["reserved_usd"], 0.001)
        self.assertEqual(result.metrics["api_calls"], 4)
        self.assertEqual(result.metrics["estimated_usd"], 0.000034)

    def test_missing_second_key_blocks_both(self):
        self.keys.side_effect = ["fake", ModelError("private")]
        result = self.team.compare_providers(live=True)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.details["error"]["provider"], "anthropic")
        self.assertIsNone(result.details["summary"]["openai"]["accuracy"])
        self.assertEqual(result.metrics["api_calls"], 0)
        self.assertNotIn("private", json.dumps(result.to_dict()))
        self.http.assert_not_called()

    def test_budget_covers_both_sides_including_retries_before_the_first_send(self):
        for limits in (LiveLimits(max_requests=5), LiveLimits(max_cost_usd=0.005999999),
                       LiveLimits(max_retries=1)):
            result = self.team.compare_providers(live=True, limits=limits)
            self.assertEqual(result.details["error"]["code"], "budget")
            self.assertEqual(result.details["rows"], [])
        self.http.assert_not_called()
        self.keys.assert_not_called()

    def test_retry_does_not_count_as_an_extra_task(self):
        self.conn.getresponse.side_effect = [
            response(503), openai({"draft": "HOLD"}), claude({"draft": "HOLD"})]
        with patch("app.providers.time.sleep"):
            result = self.team.compare_providers(live=True, case="stock", limits=LiveLimits(max_retries=1))
        self.assertEqual(result.details["paired"], 1)
        self.assertEqual(result.details["retries"], 1)
        self.assertEqual(result.details["summary"]["openai"]["api_calls"], 2)
        self.assertEqual(result.metrics["reserved_usd"], 0.001)

    def test_bad_flags_never_select_live_mode(self):
        with self.assertRaises(TypeError):
            self.team.compare_providers(live="false")
        with self.assertRaises(ValueError):
            self.team.compare_providers(live=True, case="unknown")
        with self.assertRaises(ValueError):
            Orchestrator(static_only=True).compare_providers(live=True)
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            cli.main(["providers", "--li"])
        self.http.assert_not_called()
        self.keys.assert_not_called()

    def test_cli_reports_usage_and_blocked_exit(self):
        self.conn.getresponse.side_effect = [openai({"draft": "C"}), claude({"draft": "B"})]
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(cli.main(["--metrics-json", "providers", "--live", "--case", "queue", "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["summary"]["anthropic"]["correct"], 0)
        self.assertEqual(json.loads(err.getvalue())["api_calls"], 2)
        with redirect_stdout(StringIO()) as blocked:
            self.assertEqual(cli.main(["providers", "--live", "--max-requests", "1"]), 1)
        self.assertIn("no paired score", blocked.getvalue())
        self.assertEqual(self.conn.request.call_count, 2)
