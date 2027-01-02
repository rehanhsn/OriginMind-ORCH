"""Check the same public calls a consuming Python application would make."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import Attempt, Edit, Orchestrator, Result, cli
from app.metrics import collect
from app.project_files import snapshot
from app.usage import active_run
from examples.project import create
from examples.review import quote


def approve(task, draft):
    return ()


class ReviewTests(unittest.TestCase):
    def test_review_evidence_survives_json_round_trip_without_new_fields(self):
        result = quote(50)
        data = json.loads(json.dumps(result.to_dict()))
        self.assertEqual(set(data), {"status", "details", "metrics", "answer", "verified", "patch"})
        restored = Result(**data)
        self.assertEqual(restored.attempts, result.attempts)
        first, last = restored.attempts
        self.assertIsInstance(first, Attempt)
        self.assertIsInstance(first.failures, tuple)
        self.assertFalse(first.accepted)
        self.assertTrue(last.accepted)
        self.assertEqual(last.draft, restored.verified_answer)
        self.assertEqual(first.failures, result.details["attempts"][0]["failures"])

    def test_verified_answer_requires_explicit_approval(self):
        for verified in (False, None, 1, "true"):
            with self.subTest(verified=verified):
                result = Result("completed", {}, {}, answer="draft", verified=verified)
                self.assertIsNone(result.verified_answer)
                self.assertEqual(result.attempts, ())

    def test_application_boundary_and_independent_veto(self):
        for total, answer, attempts in ((49, "$5", 1), (50, "$0", 2), (51, "$0", 1)):
            with self.subTest(total=total):
                result = quote(total)
                self.assertIsInstance(result, Result)
                self.assertEqual((result.status, result.answer, result.verified), ("accepted", answer, True))
                self.assertEqual(len(result.details["attempts"]), attempts)
                self.assertEqual(result.metrics["stages"]["verifier"]["calls"], attempts)
        first = quote(50).details["attempts"][0]
        self.assertFalse(first["criticism"])
        self.assertTrue(first["failures"])

    def test_feedback_goes_to_the_next_attempt_in_order(self):
        calls = []

        def write(task, previous, feedback):
            calls.append((task, previous, feedback))
            return "old" if not previous else "new"

        result = Orchestrator().review(
            "publish", worker=write,
            critic=lambda g, d: ["unclear"] if d == "old" else [],
            verifier=lambda g, d: ("stale",) if d == "old" else (),
        )
        self.assertEqual(calls, [("publish", "", ()), ("publish", "old", ("unclear", "stale"))])
        self.assertEqual(result.answer, "new")
        exported = result.to_dict()
        json.dumps(exported)
        exported["details"]["attempts"].clear()
        self.assertEqual(len(result.details["attempts"]), 2)

    def test_no_unapproved_answer_on_stall_or_limit(self):
        for limit, status in ((0, "revision limit"), (2, "stalled")):
            result = Orchestrator(max_revisions=limit).review(
                "write", worker=lambda *_: "draft", critic=lambda *_: ["veto"], verifier=approve)
            self.assertEqual(result.status, status)
            self.assertIs(result.verified, False)
            self.assertIsNone(result.answer)
            self.assertIsNone(result.verified_answer)
            self.assertFalse(result.attempts[-1].accepted)
            self.assertEqual(len(result.details["attempts"]), 1 if limit == 0 else 2)

    def test_invalid_callback_results_are_never_approvals(self):
        for invalid in (None, "", False, [""], [1]):
            with self.assertRaises(TypeError):
                Orchestrator().review("task", worker=lambda *_: "ok", critic=approve,
                                      verifier=lambda *_: invalid)
        with self.assertRaises(TypeError):
            Orchestrator().review("task", worker=lambda *_: " ", critic=approve, verifier=approve)

    def test_callback_errors_restore_enclosing_metrics(self):
        def broken(*args):
            raise LookupError("caller failure")

        before = active_run.get()
        with collect("parent") as metrics:
            parent = active_run.get()
            with self.assertRaisesRegex(LookupError, "caller failure"):
                Orchestrator().review("task", worker=broken, critic=approve, verifier=approve)
            self.assertIs(active_run.get(), parent)
            self.assertTrue(quote(50).verified)
        self.assertIs(active_run.get(), before)
        self.assertEqual(metrics["stages"], {})

    def test_concurrent_callers_do_not_share_history_or_counters(self):
        team = Orchestrator()

        def review(task):
            return team.review(task, worker=lambda goal, *_: goal, critic=approve, verifier=approve)

        tasks = [str(i) for i in range(8)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(review, tasks))
        self.assertEqual([r.answer for r in results], tasks)
        self.assertTrue(all(r.metrics["stages"]["worker"]["calls"] == 1 for r in results))
        self.assertEqual(len({id(r.metrics) for r in results}), len(tasks))


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.team = Orchestrator()

    def cli_json(self, *args):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(cli.main(list(args)), 0)
        return json.loads(output.getvalue())

    def test_plan_matches_cli_and_never_executes(self):
        task = "Plan introduction alongside Verify API contract then Test API"
        with patch.object(Orchestrator, "_execute", side_effect=AssertionError):
            preview = self.team.plan(task)
        self.assertEqual(preview.details["stages"], [["t1", "t2"], ["t3"]])
        self.assertIsNone(preview.verified)
        self.assertEqual(preview.details, self.cli_json("plan", task, "--json"))

    def test_clarification_and_static_policy_precede_all_work(self):
        with patch.object(Orchestrator, "_execute", side_effect=AssertionError):
            result = self.team.run("Publish my store")
            self.assertEqual(result.status, "needs clarification")
            self.assertTrue(result.details["question"])
            self.assertIsNone(result.answer)
            self.assertEqual(result.metrics["command"], "run")
            with self.assertRaisesRegex(ValueError, "Static-only"):
                Orchestrator(static_only=True).run("Plan contact then Test API")

    def test_stop_at_first_failed_contract(self):
        result = Orchestrator(max_revisions=0).run("Verify API contract then Test API")
        self.assertEqual(result.status, "failed")
        self.assertEqual(list(result.details["results"]), ["t1"])
        self.assertIs(result.verified, False)
        self.assertIsNone(result.answer)

    def test_verified_repair_returns_tested_source(self):
        result = self.team.run("Repair client extractor")
        report = result.details["results"]["t1"]
        self.assertEqual(report["execution"]["status"], "passed")
        self.assertEqual(report["code_repair"]["source"], result.answer)
        self.assertIn("def extract", result.answer)
        self.assertIs(result.verified, True)
        json.dumps(result.to_dict())

    def test_mixed_plan_cannot_claim_verification_for_portfolio(self):
        result = self.team.run("Plan introduction and contact then Verify API contract")
        self.assertEqual(result.status, "completed")
        self.assertIsNone(result.verified)
        self.assertIn("user_id", result.answer)
        self.assertIn("answer", result.details["results"]["t1"]["tree"])
        json.dumps(result.to_dict())

    def test_trace_matches_cli_without_capturing_streams_or_loading_keys(self):
        draft = "Press J twice to jump."
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err), patch("app.models.load_key", side_effect=AssertionError):
            result = self.team.hint(draft)
            plain = self.team.hint("Press J to jump.")
            self.assertTrue(self.team.run("Verify API contract").verified)
        self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))
        self.assertEqual(result.answer, "Press J to jump.")
        self.assertIs(result.verified, True)
        self.assertIsNone(plain.verified)
        self.assertIsNone(plain.verified_answer)
        self.assertEqual(result.verified_answer, result.answer)
        self.assertEqual(result.attempts, ())
        self.assertEqual(result.metrics["api_calls"], 0)
        self.assertEqual(json.loads(json.dumps(result.details)), self.cli_json("run", "--draft", draft, "--trace"))

    def test_insufficient_budget_never_downgrades_the_strategy(self):
        result = self.team.hint("Press J twice to jump.", max_steps=1)
        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.details["plan"]["strategy"], "D")
        self.assertIsNone(result.answer)
        self.assertIsNone(result.verified)
        self.assertNotIn("execution", result.metrics["stages"])

    @patch("app.reliability.perf_counter", return_value=1.0)
    def test_reliability_matches_existing_benchmark(self, clock):
        result = self.team.reliability()
        self.assertIs(result.verified, True)
        self.assertEqual(json.loads(json.dumps(result.details)), self.cli_json("reliability", "--json"))
        self.assertEqual(self.team.reliability(max_steps=1).status, "failed")

    def test_limits_are_validated(self):
        for config in (dict(workers=True), dict(workers=4), dict(max_revisions=-1), dict(static_only=1)):
            with self.assertRaises((TypeError, ValueError)):
                Orchestrator(**config)
        with self.assertRaises(ValueError):
            self.team.plan(" ")
        with self.assertRaises(ValueError):
            self.team.hint("Press J.", min_confidence=float("nan"))
        with self.assertRaises(ValueError):
            self.team.run("Test API", max_steps=True)


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        create(self.root)
        self.team = Orchestrator()
        self.edit = Edit("shipping.py", "> 50", ">= 50")

    def test_preview_is_the_default_and_execution_requires_boolean_opt_in(self):
        with patch("app.project_files.subprocess.run", side_effect=AssertionError):
            preview = self.team.project(self.root, edits=[self.edit])
            self.assertEqual((preview.status, preview.patch, preview.verified), ("preview", "", None))
            for invalid in ("false", 1, None):
                with self.assertRaises(TypeError):
                    self.team.project(self.root, run_tests=invalid)
            with self.assertRaises(ValueError):
                Orchestrator(static_only=True).project(self.root, run_tests=True)
            with self.assertRaises(ValueError):
                Orchestrator(static_only=True).reliability(projects=True)

    def test_confirmed_patch_leaves_checkout_and_tests_unchanged(self):
        before = snapshot(self.root)
        result = self.team.project(str(self.root), edits=[self.edit], run_tests=True)
        self.assertEqual(result.status, "review")
        self.assertTrue(result.verified)
        self.assertIn("+    return 0 if total >= 50 else 5", result.patch)
        self.assertNotIn("test_shipping", result.patch)
        self.assertEqual(snapshot(self.root), before)
        json.dumps(result.to_dict())

    def test_failure_has_no_patch(self):
        result = self.team.project(self.root, run_tests=True)
        self.assertEqual((result.status, result.verified, result.patch), ("failed", False, ""))

    def test_invalid_edit_and_test_file_changes_are_refused(self):
        with self.assertRaises(ValueError):
            Edit("shipping.py", "", "bad")
        with self.assertRaises(TypeError):
            self.team.project(self.root, edits=["bad"])
        with self.assertRaises(ValueError):
            self.team.project(self.root, fix="shipping.py")
        with self.assertRaises(ValueError):
            self.team.project(self.root, edits=[Edit("tests/test_shipping.py", "50", "51")])
