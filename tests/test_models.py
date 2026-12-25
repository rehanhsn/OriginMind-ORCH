"""Offline contract tests. No real credentials or live ledger are used here."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from app.models import OpenAIRoles, load_key, post_response
from app.team import Task, execute, main
from app.usage import Budget, Meter, ModelError, RESERVE, Usage


def response(reply):
    return {
        "status": "completed",
        "usage": {"input_tokens": 100, "output_tokens": 20},
        "output": [{"type": "reasoning"}, {"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(reply)}
        ]}],
    }


class LocalTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "usage.sqlite3"
        self.meter = Meter(self.path)
        self.send = Mock()
        self.roles = OpenAIRoles("test-only", send=self.send, meter=self.meter)


class ModelTests(LocalTest):
    def test_offline_default_never_loads_key_or_creates_client(self):
        with patch("app.team.load_key") as load, patch("app.team.OpenAIRoles") as client:
            with redirect_stdout(StringIO()):
                self.assertEqual(main([]), 0)
            load.assert_not_called()
            client.assert_not_called()

    def test_live_revision_uses_separate_requests_and_tracks_cost(self):
        self.send.side_effect = [
            response({"draft": "Press J."}),
            response({"findings": [{"category": "action", "quote": "Press J.", "fix": "Include jump"}],
                      "alternative": "J: jump"}),
            response({"draft": "Press J to jump."}), response({"findings": [], "alternative": ""}),
        ]
        history, _ = execute(Task(), roles=self.roles)
        self.assertEqual([a.accepted for a in history], [False, True])
        requests = [json.loads(call.args[1]) for call in self.send.call_args_list]
        for request in requests:
            self.assertFalse(request["store"])
            self.assertTrue(request["text"]["format"]["strict"])
            self.assertNotIn("previous_response_id", request)
        writer = json.loads(requests[2]["input"])
        self.assertEqual(writer["previous"], history[0].draft)
        self.assertIn("Include jump", writer["feedback"][0])
        self.assertIn("Press J.", writer["feedback"][0])
        self.assertIn("J: jump", writer["feedback"][1])
        self.assertEqual(writer["feedback"][-1], history[0].failures[0])
        self.assertEqual(json.loads(requests[3]["input"]),
                         {"goal": Task().goal, "draft": history[1].draft})
        self.assertEqual((self.meter.inputs, self.meter.outputs), (400, 80))
        self.assertEqual(self.meter.cost, 80_000)
        self.assertEqual(self.meter.pending, 0)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT run_id, SUM(amount) FROM calls GROUP BY run_id").fetchall(),
                         [(self.meter.run_id, self.meter.cost)])

    def test_false_approval_cannot_bypass_local_check(self):
        self.send.side_effect = [response({"draft": "Press J to crouch, not to jump."}),
                                 response({"findings": [], "alternative": ""})]
        history, _ = execute(Task(max_revisions=0), roles=self.roles)
        self.assertFalse(history[0].accepted)
        self.assertTrue(history[0].failures)

    def test_invalid_drafts_and_reviews_cannot_pass(self):
        for draft in ["", "  ", "line\nbreak", 123, "x" * 501]:
            self.send.return_value = response({"draft": draft})
            with self.subTest(draft=draft), self.assertRaises(ModelError):
                self.roles.write("goal", "", ())
        for findings in [None, ["bad"], [{"fix": "missing evidence"}], [{"evidence": "", "fix": "x"}]]:
            roles = OpenAIRoles("test-only", send=self.send, meter=Meter(self.path))
            self.send.return_value = response({"findings": findings})
            with self.subTest(findings=findings), self.assertRaises(ModelError):
                roles.critique("goal", "draft")

    def test_refusal_incomplete_and_invalid_json_still_count(self):
        bad = response({})
        bad["output"][1]["content"] = [{"type": "refusal"}]
        invalid = response({})
        invalid["output"][1]["content"][0]["text"] = "{"
        for reply in [bad, dict(response({}), status="incomplete"), invalid]:
            self.send.return_value = reply
            with self.assertRaises(ModelError):
                self.roles.critique("goal", "draft")
        self.assertEqual(self.meter.cost, 60_000)
        self.assertEqual(self.meter.pending, 0)

    def test_missing_usage_keeps_reservation_and_stops_cli(self):
        self.send.return_value = dict(response({"draft": "Press J."}), usage=None)
        with patch("app.team.load_key", return_value="test-only"), patch("app.team.OpenAIRoles", return_value=self.roles):
            with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
                self.assertEqual(main(["--provider", "openai"]), 3)
        self.assertIn("Unconfirmed", out.getvalue())
        self.assertIn("usage", err.getvalue())
        self.assertNotIn("ACCEPTED", out.getvalue())
        self.assertEqual(self.meter.pending, RESERVE)

    def test_reject_before_request(self):
        with self.assertRaisesRegex(ModelError, "request limit"):
            execute(Task(max_revisions=3), roles=self.roles)
        with self.assertRaisesRegex(ModelError, "4096"):
            self.roles.write("x" * 5000, "", ())
        self.send.assert_not_called()
        self.assertFalse(self.path.exists())

    def test_key_loading_and_precedence(self):
        path = self.path.parent / ".env.local"
        with patch.dict("os.environ", {"OPENAI_API_KEY": ""}):
            with self.assertRaises(ModelError):
                load_key(path)
            path.write_text('OPENAI_API_KEY="file-value"\n', encoding="utf-8")
            self.assertEqual(load_key(path), "file-value")
        with patch.dict("os.environ", {"OPENAI_API_KEY": "environment-value"}):
            self.assertEqual(load_key(path), "environment-value")

    def test_http_failure_no_retry_or_error_body(self):
        with patch("http.client.HTTPSConnection") as connection:
            conn = connection.return_value
            conn.getresponse.return_value.status = 429
            with self.assertRaisesRegex(ModelError, "429") as error:
                post_response("test-only", b"{}")
            self.assertNotIn("test-only", str(error.exception))
            conn.request.assert_called_once()
            conn.close.assert_called_once()


class BudgetTests(LocalTest):
    def test_pricing_and_token_validation(self):
        usage = Usage.parse({"input_tokens": 100, "output_tokens": 20,
                             "input_tokens_details": {"cached_tokens": 30, "cache_write_tokens": 10}})
        self.assertEqual(usage.cost, 60 * 100 + 30 * 10 + 10 * 125 + 20 * 500)
        for tokens in [-1, True, None, 3.14]:
            with self.assertRaises(ModelError):
                Usage.parse({"input_tokens": tokens, "output_tokens": 0})

    def test_run_and_request_limits(self):
        for budget in [Budget(run=RESERVE), Budget(requests=1)]:
            meter = Meter(self.path, budget)
            meter.reserve("writer")
            with self.assertRaises(ModelError):
                meter.reserve("critic")

    def test_new_runs_share_daily_and_monthly_limits(self):
        ticket = self.meter.reserve("writer")
        for budget in [Budget(day=RESERVE), Budget(month=RESERVE)]:
            with self.assertRaises(ModelError):
                Meter(self.path, budget).reserve("writer")
        self.meter.settle(ticket, Usage(100, 20))
        Meter(self.path, Budget(day=RESERVE + 20_000)).reserve("critic")
        with self.assertRaises(ModelError):
            self.meter.settle(ticket, Usage(0, 0))
