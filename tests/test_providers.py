"""Offline contract tests using the real HTTP adapters with fake connections."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sqlite3
import ssl
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import LiveLimits, Orchestrator, models
from app.task_plan import offline
from app.usage import Meter, ModelError, RESERVE, active_run


def response(status=200, data=None, wait=None):
    result = Mock(status=status)
    result.getheader.return_value = wait
    result.read.return_value = json.dumps(data).encode()
    return result


def openai(reply, *, status="completed", usage=None):
    return response(data={
        "status": status,
        "usage": usage if usage is not None else {"input_tokens": 100, "output_tokens": 20},
        "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps(reply)}]}],
    })


def claude(reply, *, stop="end_turn", usage=None):
    return response(data={
        "stop_reason": stop,
        "usage": usage if usage is not None else {"input_tokens": 20, "output_tokens": 10},
        "content": [{"type": "text", "text": json.dumps(reply)}],
    })


def approve(*args):
    return ()


class ProviderTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "usage.sqlite3"
        self.team = Orchestrator()
        self.meter = self.start(patch("app.providers.Meter", side_effect=lambda budget: Meter(self.path, budget)))
        self.original_loader = models.load_key
        self.key = self.start(patch("app.models.load_key", side_effect=lambda **kw: "secret-" + kw["variable"]))
        self.connection = self.start(patch("http.client.HTTPSConnection"))
        self.conn = self.connection.return_value
        self.sleep = self.start(patch("app.providers.time.sleep"))

    def start(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def queue(self, *items):
        self.conn.getresponse.side_effect = items

    def ledger(self):
        db = sqlite3.connect(self.path)
        try:
            return db.execute("SELECT role,amount,inputs,outputs FROM calls ORDER BY rowid").fetchall()
        finally:
            db.close()

    def test_generate_is_explicit_and_unverified(self):
        self.queue(openai({"draft": "Hello"}))
        result = self.team.generate("Greet me", provider="openai", limits=LiveLimits(timeout_seconds=9))
        self.assertEqual((result.status, result.verified, result.answer), ("generated", None, "Hello"))
        self.assertIsNone(result.verified_answer)
        self.connection.assert_called_once_with("api.openai.com", timeout=9)
        method, endpoint, raw, headers = self.conn.request.call_args.args
        self.assertEqual((method, endpoint), ("POST", "/v1/responses"))
        self.assertEqual(headers["Authorization"], "Bearer secret-OPENAI_API_KEY")
        self.assertNotIn("x-api-key", headers)
        body = json.loads(raw)
        self.assertEqual(body["model"], "gpt-6-luna")
        self.assertIs(body["store"], False)
        self.assertEqual(body["max_output_tokens"], 512)
        self.assertEqual(result.metrics["total_tokens"], 120)
        self.assertEqual(result.metrics["estimated_usd"], 0.00002)
        self.assertEqual(self.ledger(), [("openai.worker", 20000, 100, 20)])
        self.assertNotIn("secret-", json.dumps(result.to_dict()))

    def test_anthropic_normalizes_cache_counts_and_cost(self):
        usage = dict(input_tokens=80, output_tokens=20, cache_read_input_tokens=10,
                     cache_creation_input_tokens=10, cache_creation={"ephemeral_1h_input_tokens": 4})
        self.queue(claude({"draft": "Hello"}, usage=usage))
        result = self.team.generate("Greet me", provider="anthropic")
        self.connection.assert_called_once_with("api.anthropic.com", timeout=30)
        method, endpoint, raw, headers = self.conn.request.call_args.args
        self.assertEqual((method, endpoint), ("POST", "/v1/messages"))
        self.assertEqual(headers["x-api-key"], "secret-ANTHROPIC_API_KEY")
        self.assertNotIn("Authorization", headers)
        self.assertEqual(headers["anthropic-version"], "2023-06-01")
        body = json.loads(raw)
        self.assertEqual(body["model"], "claude-haiku-5-5")
        self.assertEqual(body["max_tokens"], 512)
        self.assertEqual(body["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(result.metrics["input_tokens"], 100)
        self.assertEqual(result.metrics["cache_write_tokens"], 10)
        self.assertEqual(result.metrics["cached_input_tokens"], 10)
        self.assertEqual(result.metrics["estimated_usd"], 0.00001965)
        self.assertEqual(self.ledger(), [("anthropic.worker", 19650, 100, 20)])

    def test_mixed_roles_share_a_meter_and_local_check_can_veto(self):
        self.queue(openai({"draft": "wrong"}), claude({"issues": []}),
                   openai({"draft": "right"}), claude({"issues": []}))
        result = self.team.review("answer", worker="openai", critic="anthropic",
                                  verifier=lambda g, d: () if d == "right" else ("Fix the value",))
        self.assertEqual((result.status, result.answer, result.verified), ("accepted", "right", True))
        self.assertEqual(self.meter.call_count, 1)
        self.assertEqual(result.details["retries"], 0)
        self.assertEqual(len(result.details["attempts"]), 2)
        self.assertEqual(result.metrics["roles"]["openai.worker"]["api_calls"], 2)
        self.assertEqual(result.metrics["roles"]["anthropic.critic"]["api_calls"], 2)
        self.assertEqual(result.metrics["estimated_usd"], 0.000054)
        next_call = json.loads(self.conn.request.call_args_list[2].args[2])
        self.assertEqual(json.loads(next_call["input"])["feedback"], ["Fix the value"])

    def test_local_worker_and_live_critic(self):
        self.queue(openai({"issues": ["please be specific"]}))
        r = Orchestrator(max_revisions=0).review(
            "answer", worker=lambda *_: "maybe", critic="openai", verifier=approve)
        self.assertEqual((r.status, r.answer, r.verified), ("revision limit", None, False))
        self.assertEqual(r.details["attempts"][0]["criticism"], ("please be specific",))
        self.assertEqual(r.metrics["api_calls"], 1)

    def test_plan_validates_both_provider_shapes_without_executing(self):
        proposal = offline("Verify API contract", 4)
        self.queue(claude(proposal), openai({"nonsense": "secret-data"}))
        with patch.object(Orchestrator, "_execute", side_effect=AssertionError):
            good = self.team.plan("Verify API contract", provider="anthropic")
            bad = self.team.plan("Verify API contract", provider="openai")
        self.assertEqual((good.status, good.details["provider"], good.verified), ("ready", "anthropic", None))
        self.assertEqual(bad.details["error"]["code"], "invalid_response")
        self.assertNotIn("secret-data", json.dumps(bad.to_dict()))
        self.assertEqual(bad.metrics["total_tokens"], 120)

    def test_no_implicit_live_calls_or_key_reads(self):
        self.assertEqual(self.team.plan("Verify API contract").status, "ready")
        self.assertTrue(self.team.review("ok", worker=lambda *_: "yes", critic=approve, verifier=approve).verified)
        static = Orchestrator(static_only=True)
        with self.assertRaises(ValueError):
            static.generate("test", provider="openai")
        with self.assertRaises(ValueError):
            static.plan("task", provider="anthropic")
        with self.assertRaises(ValueError):
            static.review("task", worker="openai", critic=approve, verifier=approve)
        with self.assertRaises(TypeError):
            self.team.review("task", worker="openai", critic=approve, verifier="anthropic")
        with self.assertRaises(ValueError):
            self.team.generate("task", provider="https://arbitrary.example")
        self.key.assert_not_called()
        self.connection.assert_not_called()
        self.assertFalse(self.path.exists())

    def test_preflight_all_keys_before_sending_a_paid_draft(self):
        self.key.side_effect = ["test-only", ModelError("secret-data")]
        result = self.team.review("answer", worker="openai", critic="anthropic", verifier=approve)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.details["error"]["role"], "critic")
        self.assertEqual(result.details["error"]["code"], "credentials")
        self.assertNotIn("secret-data", json.dumps(result.to_dict()))
        self.assertEqual(result.metrics["api_calls"], 0)
        self.connection.assert_not_called()

    def test_key_selection_never_substitutes_openai_for_anthropic(self):
        path = self.path.parent / "fake.env"
        path.write_text("OPENAI_API_KEY=test-only\n", encoding="utf8")
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
            with self.assertRaises(ModelError):
                self.original_loader(path, variable="ANTHROPIC_API_KEY")

    def test_run_budget_checks_the_next_reservation_not_only_the_spend(self):
        self.queue(openai({"draft": "one"}))
        result = self.team.review("task", worker="openai", critic="anthropic", verifier=approve,
                                  limits=LiveLimits(max_cost_usd=0.001019999))
        self.assertEqual((result.status, result.answer, result.verified), ("blocked", None, None))
        self.assertEqual(result.details["error"]["code"], "budget")
        self.assertEqual(result.metrics["estimated_usd"], 0.00002)
        self.assertEqual(self.conn.request.call_count, 1)

    def test_zero_spend_and_oversized_inputs_never_go_on_the_wire(self):
        for task, limits, code in (("small", LiveLimits(max_cost_usd=0), "budget"),
                                   ("x" * 5000, LiveLimits(), "request_size")):
            r = self.team.generate(task, provider="openai", limits=limits)
            self.assertEqual((r.status, r.details["error"]["code"]), ("blocked", code))
            self.assertEqual(r.metrics["api_calls"], 0)
        self.connection.assert_not_called()

    def test_retry_after_honored_and_unknown_request_stays_reserved(self):
        self.queue(response(429, wait="2"), openai({"draft": "ok"}))
        r = self.team.generate("task", provider="openai", limits=LiveLimits(max_retries=1))
        self.sleep.assert_called_once_with(2)
        self.assertEqual(r.details["retries"], 1)
        self.assertEqual((r.answer, r.metrics["api_calls"], r.metrics["unconfirmed_calls"]), ("ok", 2, 1))
        self.assertEqual(r.metrics["reserved_usd"], 0.001)
        self.assertEqual(self.ledger()[0], ("openai.worker", RESERVE, None, None))
        self.assertEqual(self.conn.close.call_count, 2)

    def test_timeout_and_service_failure_exhaust_bounded_retries(self):
        self.queue(TimeoutError("secret"), response(529), response(503))
        r = self.team.generate("task", provider="anthropic", limits=LiveLimits(max_retries=2))
        self.assertEqual([call.args[0] for call in self.sleep.call_args_list], [0.5, 1])
        self.assertEqual(r.details["retries"], 2)
        self.assertEqual((r.status, r.details["error"]["http_status"]), ("failed", 503))
        self.assertEqual((r.metrics["api_calls"], r.metrics["reserved_usd"]), (3, 0.003))
        self.assertIsNone(r.answer)

    def test_retry_cannot_bypass_request_or_dollar_limit(self):
        for limits in (LiveLimits(max_requests=1, max_retries=2),
                       LiveLimits(max_cost_usd=0.001, max_retries=2)):
            self.queue(response(503))
            r = self.team.generate("task", provider="openai", limits=limits)
            self.assertEqual((r.status, r.details["error"]["code"]), ("blocked", "budget"))
            self.assertEqual(r.metrics["api_calls"], 1)
            self.assertEqual(r.details["retries"], 0)
            self.assertEqual(r.details["error"]["http_status"], 503)
        self.sleep.assert_not_called()

    def test_default_single_attempt_and_non_retryable_failures(self):
        for item, code, retries in (
                (response(500), "http", 0), (response(401), "authentication", 2),
                (response(403), "permission", 2), (response(302), "http", 2),
                (response(429), "rate_limit", 2), (response(429, wait="20"), "rate_limit", 2),
                (response(429, wait="invalid"), "rate_limit", 2),
                (ssl.SSLError("secret"), "connection", 2), (TimeoutError("secret"), "timeout", 0)):
            with self.subTest(code=code):
                self.queue(item)
                result = self.team.generate("private", provider="openai", limits=LiveLimits(max_retries=retries))
                self.assertEqual(result.details["error"]["code"], code)
                self.assertEqual(result.metrics["api_calls"], 1)
                self.assertNotIn("secret", json.dumps(result.to_dict()))
        self.sleep.assert_not_called()

    def test_failed_response_cannot_leak_keys_prompts_or_bodies(self):
        error = response(401, {"body": "private"})
        self.queue(error)
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            r = self.team.review("task-data", worker="openai", critic=approve, verifier=approve)
        self.assertEqual(out.getvalue() + err.getvalue(), "")
        error.read.assert_not_called()
        for item in ("private", "secret-", "task-data"):
            self.assertNotIn(item, json.dumps(r.to_dict()))
        self.assertEqual(r.metrics["unconfirmed_calls"], 1)

    def test_invalid_usage_is_never_free_or_retried(self):
        for provider, bad in [("openai", openai({}, usage={})),
                              ("anthropic", claude({}, usage={"input_tokens": True, "output_tokens": 1})),
                              ("openai", response(data=[]))]:
            self.queue(bad)
            r = self.team.generate("task", provider=provider, limits=LiveLimits(max_retries=1))
            self.assertEqual(r.details["error"]["code"], "invalid_usage")
            self.assertEqual(r.metrics["reserved_usd"], 0.001)
            self.assertIsNone(r.answer)
        self.sleep.assert_not_called()

    def test_invalid_replies_still_settle_usage(self):
        refused = response(data={"status": "completed", "usage": {"input_tokens": 12, "output_tokens": 8},
                                 "output": [{"type": "message", "content": [{"type": "refusal"}]}]})
        for provider, bad, expected in [
                ("openai", openai({"draft": ""}), "invalid_response"),
                ("openai", openai({"draft": "answer"}, status="incomplete"), "incomplete"),
                ("openai", refused, "refused"),
                ("anthropic", claude({}, stop="refusal"), "refused"),
                ("anthropic", claude({"draft": "secret"}, stop="max_tokens"), "incomplete"),
                ("anthropic", claude({"draft": "ok", "other": True}), "invalid_response")]:
            self.queue(bad)
            result = self.team.generate("task", provider=provider, limits=LiveLimits(max_retries=1))
            self.assertEqual(result.details["error"]["code"], expected)
            self.assertGreater(result.metrics["estimated_usd"], 0)
            self.assertEqual(result.metrics["reserved_usd"], 0)
            self.assertIsNone(result.answer)
        self.sleep.assert_not_called()

    def test_bad_critic_output_does_not_approve_a_draft(self):
        self.queue(claude({"issues": "none"}))
        r = self.team.review("task", worker=lambda *_: "hidden", critic="anthropic", verifier=approve)
        self.assertEqual(r.details["error"]["role"], "critic")
        self.assertIsNone(r.verified)
        self.assertNotIn("hidden", json.dumps(r.to_dict()))
        self.assertEqual(r.attempts, ())
        self.assertIsNone(r.verified_answer)

    def test_ledger_error_stops_before_http(self):
        self.path.mkdir()
        r = self.team.generate("task", provider="openai")
        self.assertEqual(r.details["error"]["code"], "ledger")
        self.connection.assert_not_called()

    def test_daily_limit_is_shared_by_both_providers(self):
        self.queue(response(503))
        self.team.generate("first", provider="openai")
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE calls SET amount=?", (200_000_000,))
        db.close()
        blocked = self.team.generate("next", provider="anthropic")
        self.assertEqual(blocked.details["error"]["code"], "budget")
        self.assertIn("Daily", blocked.details["error"]["message"])
        self.assertEqual(blocked.metrics["api_calls"], 0)
        self.assertEqual(self.conn.request.call_count, 1)

    def test_bad_json_and_abnormally_large_bodies_are_not_retried(self):
        for raw in (b"not-json", b"x" * 1_048_577):
            bad = response()
            bad.read.return_value = raw
            self.queue(bad)
            r = self.team.generate("test", provider="anthropic", limits=LiveLimits(max_retries=2))
            self.assertEqual(r.details["error"]["code"], "invalid_response")
            self.assertEqual(r.metrics["unconfirmed_calls"], 1)
            self.assertEqual(r.details["retries"], 0)

    def test_above_estimate_is_recorded_and_stops_the_team(self):
        self.queue(openai({"draft": "ok"}, usage={"input_tokens": 11_000, "output_tokens": 1}))
        r = self.team.review("task", worker="openai", critic="anthropic", verifier=approve)
        self.assertEqual(r.details["error"]["code"], "accounting")
        self.assertGreater(r.metrics["estimated_usd"], 0.001)
        self.assertEqual(r.metrics["reserved_usd"], 0)
        self.assertEqual(self.conn.request.call_count, 1)
        self.assertIsNone(r.answer)

    def test_limits_reject_ambiguous_or_invalid_values(self):
        for config in (dict(max_requests=True), dict(max_cost_usd=True), dict(max_cost_usd=-1),
                       dict(max_cost_usd=float("nan")), dict(max_cost_usd=float("inf")),
                       dict(timeout_seconds=0), dict(max_retries=3), dict(max_retries=0.5)):
            with self.assertRaises(ValueError):
                LiveLimits(**config)
        self.assertEqual(LiveLimits(max_cost_usd=0.0009999999).budget().run, RESERVE - 1)

    def test_callback_exception_propagates_and_restores_context(self):
        before = active_run.get()
        self.queue(openai({"draft": "ok"}))
        with self.assertRaisesRegex(LookupError, "local error"):
            self.team.review("task", worker="openai", critic=approve,
                             verifier=Mock(side_effect=LookupError("local error")))
        self.assertIs(active_run.get(), before)
        self.assertEqual(len(self.ledger()), 1)
