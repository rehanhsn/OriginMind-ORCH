"""A paraphrase can keep its exact text only when the full instruction matches."""
from contextlib import redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

from app import cli, unseen
from app.benchmark_cases import CASES as ORIGINAL
from app.critic import verify_hint
from app.routing import StepLimit, hint_plan, run_hint
from app.team import Task
from app.unseen_cases import CASES, PAIRS
from app.wording import recognize


class WordingTests(unittest.TestCase):
    def test_preserve_the_original_text_without_relaxing_the_exact_verifier(self):
        task = Task("Space", "jump over fence")
        for text in ("Tap Space once to jump over fence!", "Jump over fence using Space.",
                     "To jump over fence, hit Space.", "Space will jump over fence.",
                     "JUMP OVER FENCE (Space)"):
            with self.subTest(text=text):
                self.assertTrue(verify_hint(task, text))
                plan = hint_plan(task, text, max_steps=1)
                self.assertIsNotNone(plan["wording_match"])
                self.assertEqual(plan["strategy"], "A")
                self.assertFalse(plan["uses_verifier"])
                result = run_hint(task, text, plan["strategy"])
                self.assertEqual(result["answer"], text)
                self.assertEqual(result["trace"], ["draft"])

    def test_near_misses_do_not_bypass_review(self):
        task = Task("Tab", "open menu", 64)
        for draft in ("Press Tab twice to open menu.", "Tap Tab and X to open menu.",
                      "Do not press Tab to open menu.", "Maybe press Tab to open menu.",
                      "Use Tab to open menu?", "Hit Tab to open menu and quit.",
                      "Open menu using Shift+Tab.", "Open menu (tab).",
                      "Tab opens the menus.", "Tab will open the menu after a delay.",
                      "Press Tab once to open menu. Press Tab again.",
                      "Hold Tab to open menu.", "Open menu using Tab then wait.",
                      "To open menu, press Tab or Escape.", "Open menu with Tab\n",
                      "Press Tab once to open menu\u200b.", "Tap T\u0430b to open menu."):
            with self.subTest(draft=draft):
                self.assertIsNone(recognize(task, draft))
                with self.assertRaises(ValueError):
                    hint_plan(task, draft, max_steps=1)

    def test_length_and_article_boundaries(self):
        draft = "F9 opens the file."
        self.assertTrue(recognize(Task("F9", "open file", len(draft)), draft))
        self.assertIsNone(recognize(Task("F9", "open file", len(draft)-1), draft))
        self.assertIsNone(recognize(Task("F9", "open the file"), "F9 opens file."))
        self.assertIsNone(recognize(Task("F9", "open a file"), draft))
        self.assertIsNone(recognize(Task("F9", "open the file"), "F9 opens the the file."))

    def test_no_invalid_match_or_label_dependency(self):
        for case in ORIGINAL + CASES + PAIRS:
            if not case.correct:
                with self.subTest(case=case.name):
                    self.assertIsNone(recognize(case.task, case.draft))
                    self.assertNotEqual(hint_plan(case.task, case.draft)["strategy"], "A")

    def test_budget_never_changes_what_is_recognized(self):
        task = Task("F1", "show or hide map")
        for limit in range(1, 6):
            good = hint_plan(task, "Tap F1 once to show or hide map.", max_steps=limit)
            self.assertEqual(good["strategy"], "A")
            self.assertEqual(good["profile_strategy"], "D")
            if limit < 5:
                with self.assertRaises(StepLimit):
                    hint_plan(task, "Tap F1 twice to show or hide map.", max_steps=limit)

    def test_template_baseline_reproduces_the_original_miss(self):
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(cli.main(["unseen", "--pairs", "--templates", "--json"]), 0)
        report = json.loads(output.getvalue())
        self.assertEqual((report["drafts"], report["goals"], report["api_calls"]), (18, 9, 0))
        self.assertEqual(report["summary"]["profile"]["correct"], 18)
        self.assertEqual(report["summary"]["routed"]["correct"], 18)
        self.assertEqual(report["summary"]["profile"]["steps"], 72)
        self.assertEqual(report["summary"]["routed"]["steps"], 42)
        self.assertEqual(report["wording"]["profile"]["unnecessary_rewrites"], 9)
        self.assertEqual(report["wording"]["routed"],
                         dict(valid=9, preserved=8, unnecessary_rewrites=1, blocked=0, invalid_preserved=0))
        miss = unseen.evaluate("synonym-valid", templates=True)["cases"][0]
        self.assertIsNone(miss["plan"]["wording_match"])
        self.assertIn("rewrite", miss["routed"]["trace"])
        limited = unseen.evaluate(max_steps=1, pairs=True, templates=True)
        self.assertEqual(limited["wording"]["routed"]["blocked"], 1)
        self.assertEqual(limited["wording"]["routed"]["unnecessary_rewrites"], 0)

    def test_normal_cli_does_no_review_for_recognized_wording(self):
        with patch("app.routing.review_hint", side_effect=AssertionError), \
                patch("app.routing.verify_hint", side_effect=AssertionError), \
                patch("app.routing.offline_revision", side_effect=AssertionError), \
                redirect_stdout(StringIO()) as output:
            self.assertEqual(cli.main(["run", "--draft", "Tap J once to jump.", "--trace"]), 0)
        trace = json.loads(output.getvalue())
        self.assertEqual(trace["plan"]["wording_match"], "key first")
        self.assertEqual(trace["result"]["answer"], "Tap J once to jump.")
        self.assertEqual(trace["result"]["steps"], 1)
