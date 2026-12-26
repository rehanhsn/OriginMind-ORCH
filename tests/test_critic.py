"""Regression tests for review quality, bounded recovery and independent scoring."""
from contextlib import redirect_stdout
from io import StringIO
import json
from unittest import TestCase
from unittest.mock import patch

from app.critic import review_hint, verify_hint
from app.evaluate import CASES, Score, compare, main as evaluate
from app.models import parse_review
from app.orchestrator import Attempt, best_verified, run_rounds
from app.team import Task, execute, main
from tests.test_models import LocalTest, response
from app.usage import ModelError


BAD = "Press J or K to jump."
GOOD = "Press J to jump."
FINDING = {"category": "ambiguity", "quote": "or K", "fix": "Remove the extra key."}
REJECT = {"findings": [FINDING], "alternative": GOOD}
PASS = {"findings": [], "alternative": ""}


class CriticTests(TestCase):
    def test_grounded_finding_and_revision(self):
        history, _ = execute(Task(), initial_draft=BAD)
        first, second = history
        self.assertEqual(first.review.findings[0].category, "ambiguity")
        self.assertIn(first.review.findings[0].quote, first.draft)
        self.assertEqual(first.review.alternative, second.draft)
        self.assertEqual(second.draft, GOOD)
        self.assertTrue(second.accepted)
        self.assertTrue(first.issues - second.issues)
        self.assertFalse(second.issues - first.issues)

    def test_critic_and_verifier_answer_different_questions(self):
        task = Task("A", "move left")
        draft = "Move left using A."
        self.assertFalse(review_hint(task, draft).findings)
        self.assertTrue(verify_hint(task, draft))
        self.assertTrue(review_hint(task, "Move left using B.").findings)

    def test_multiple_commands_across_sentences(self):
        draft = "Use Q to run. Tap E to block."
        review = review_hint(Task("Q", "block"), draft)
        self.assertIn("contradiction", {item.category for item in review.findings})

    def test_invented_evidence_and_inconsistent_reviews_fail_closed(self):
        invalid = [
            dict(REJECT, findings=[dict(FINDING, quote="not in the draft")]),
            dict(REJECT, findings=[dict(FINDING, category="style")]),
            dict(REJECT, findings=[dict(FINDING, fix=" ")]),
            dict(REJECT, findings=[FINDING] * 4),
            dict(REJECT, findings=[]), dict(REJECT, alternative=BAD),
            dict(REJECT, alternative=""), dict(REJECT, approved=True),
        ]
        for payload in invalid:
            with self.subTest(reply=payload), self.assertRaises(ModelError):
                parse_review(payload, BAD)
        self.assertEqual(parse_review(REJECT, BAD).findings[0].quote, "or K")
        self.assertFalse(parse_review(PASS, GOOD).feedback)

    def test_repeated_nonconsecutive_draft_stops_loop(self):
        drafts = iter(("a", "b", "a"))
        history = run_rounds("goal", lambda *_: Attempt(next(drafts), ("revise",), ()), 5)
        self.assertEqual(len(history), 3)
        self.assertFalse(history[-1].accepted)

    def test_best_local_pass_cannot_override_critic_veto(self):
        earlier = Attempt(GOOD, ("review again",), ())
        worse = Attempt(BAD, (), ("bad key",))
        accepted = Attempt("J: jump", (), ())
        self.assertIsNone(best_verified([worse]))
        self.assertIs(best_verified([earlier, worse]), earlier)
        self.assertFalse(earlier.accepted)
        self.assertIs(best_verified([earlier, worse, accepted]), accepted)

    def test_cli_reports_recovery(self):
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main(["--draft", BAD]), 0)
        self.assertIn("Issues resolved:", output.getvalue())
        self.assertIn("Consider this alternative:", output.getvalue())
        for draft in (42, " ", "two\nlines", "x" * 501):
            with self.assertRaises(ValueError):
                execute(Task(), initial_draft=draft)

    def test_frozen_comparison_and_same_verifier(self):
        before, after = compare(CASES)
        self.assertEqual(before, Score(18, 8, 1, 0))
        self.assertEqual(after, Score(18, 0, 0, 0))
        with patch("app.evaluate.load_key") as load, redirect_stdout(StringIO()) as output:
            self.assertEqual(evaluate([]), 0)
        load.assert_not_called()
        self.assertIn("11/11", output.getvalue())


class LiveReviewTests(LocalTest):
    def test_paired_cli_stays_inside_one_budget(self):
        contradiction = dict(REJECT, findings=[dict(FINDING, category="contradiction", quote="not")])
        self.send.side_effect = ([response({"findings": []}) for _ in range(3)] +
                                 [response(REJECT), response(PASS), response(contradiction)])
        with patch("app.evaluate.load_key", return_value="test-only"), \
                patch("app.evaluate.OpenAIRoles", return_value=self.roles), redirect_stdout(StringIO()) as out:
            self.assertEqual(evaluate(["--live"]), 0)
        self.assertIn("Evidence review: 3/3", out.getvalue())
        self.assertIn("API requests: 6", out.getvalue())
        self.assertEqual(self.send.call_count, 6)

    def test_draft_skips_writer_request_and_alternative_cannot_approve_itself(self):
        self.send.side_effect = [response(REJECT), response({"draft": GOOD}), response(PASS)]
        history, _ = execute(Task(max_revisions=1), roles=self.roles, initial_draft=BAD)
        self.assertEqual(self.meter.requests, 3)
        self.assertEqual([a.accepted for a in history], [False, True])
        inputs = [json.loads(json.loads(call.args[1])["input"]) for call in self.send.call_args_list]
        self.assertEqual(inputs[0], {"goal": Task().goal, "draft": BAD})
        self.assertIn(GOOD, inputs[1]["feedback"][1])
        self.assertEqual(inputs[2], {"goal": Task().goal, "draft": GOOD})

    def test_preflight_and_compact_strategy(self):
        with self.assertRaisesRegex(ModelError, "No permitted hint"):
            execute(Task(max_chars=1), roles=self.roles)
        self.send.assert_not_called()
        self.send.side_effect = [response({"draft": "J: jump"}), response(PASS)]
        history, _ = execute(Task(max_chars=7), roles=self.roles)
        self.assertTrue(history[-1].accepted)
        data = json.loads(json.loads(self.send.call_args_list[0].args[1])["input"])
        self.assertIn("KEY: ACTION", data["feedback"][0])

    def test_invalid_evidence_stops_without_retry_and_counts_tokens(self):
        self.send.return_value = response(dict(REJECT, findings=[dict(FINDING, quote="invented")]))
        with self.assertRaisesRegex(ModelError, "quote"):
            execute(Task(), roles=self.roles, initial_draft=BAD)
        self.assertEqual(self.meter.requests, 1)
        self.assertGreater(self.meter.cost, 0)

    def test_paired_live_evaluation_checks_capacity_and_hides_labels(self):
        with self.assertRaisesRegex(ModelError, "remaining"):
            compare(CASES, self.roles)
        self.send.assert_not_called()
        self.send.side_effect = [response({"findings": []}), response(REJECT)]
        before, after = compare(CASES[:1], self.roles)
        self.assertEqual(before.false_approvals, 1)
        self.assertEqual(after.false_approvals, 0)
        for call in self.send.call_args_list:
            inputs = json.loads(json.loads(call.args[1])["input"])
            self.assertEqual(inputs, {"goal": Task().goal, "draft": BAD})
