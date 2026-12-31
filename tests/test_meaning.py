"""Meaning can survive a rewrite. A changed requirement cannot."""
from contextlib import redirect_stdout
from dataclasses import replace
from io import StringIO
import json
import unittest

from app import cli, unseen
from app.benchmark_cases import CASES
from app.compare import CASES as REVIEW
from app.critic import verify_hint
from app.meaning import verify_meaning
from app.routing import StepLimit, hint_plan
from app.team import Task
from app.unseen_cases import MEANING, PAIRS


class MeaningTests(unittest.TestCase):
    def test_route_preserves_the_exact_input_and_explains_the_equivalence(self):
        draft = "To STORE the document, press S!"
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(cli.main(["run", "--key", "S", "--action", "save document",
                                       "--draft", draft, "--max-steps", "1", "--trace"]), 0)
        trace = json.loads(output.getvalue())
        self.assertEqual(trace["plan"]["strategy"], "A")
        self.assertIn("'store the document' means 'save document'", trace["plan"]["reason"])
        self.assertEqual(trace["result"]["answer"], draft)
        self.assertEqual(trace["result"]["trace"], ["draft"])
        self.assertTrue(verify_hint(Task("S", "save document"), draft))

    def test_compact_replay_and_whole_action_equivalents_work_in_both_directions(self):
        case = unseen.CASES[0]
        self.assertTrue(case.grade("F1: Show or hide map."))
        self.assertTrue(case.grade("F1: Toggle the map!"))
        self.assertFalse(case.grade("F1: Hide map."))
        self.assertFalse(case.grade("f1: Show or hide map."))
        self.assertTrue(verify_meaning(Task("M", "toggle map"), "Press M to show or hide map."))
        self.assertTrue(verify_meaning(Task("R", "reload the page"), "Refresh page using R."))
        self.assertIsNone(verify_meaning(Task("S", "save credentials"), "S: Store credentials."))

    def test_no_partial_match_key_change_or_extra_instruction(self):
        task = Task("Esc", "dismiss alert")
        for draft in ("Esc: Close the alert?", "esc: Close the alert.", "Esc: Close all alerts.",
                      "Esc: Close the alert twice.", "Esc: Close the alert and quit.",
                      "Esc: Never close the alert.", "Esc: Maybe close the alert.",
                      "Press Alt+Esc to close the alert.", "Press Esc twice to close the alert.",
                      "Hold Esc to close the alert.", "Esc: Close the alert.\n",
                      "Esc: Cl\u043ese the alert.", "Esc: Close the alert\u200b."):
            with self.subTest(draft=draft):
                self.assertIsNone(verify_meaning(task, draft))
                if draft.isprintable():
                    with self.assertRaises(StepLimit):
                        hint_plan(task, draft, max_steps=1)
                else:
                    with self.assertRaisesRegex(ValueError, "visible single-line draft"):
                        hint_plan(task, draft, max_steps=1)

    def test_check_length_before_normalizing_or_changing_the_action(self):
        text = "F12: Store the document."
        task = Task("F12", "save document", len(text))
        self.assertTrue(verify_meaning(task, text))
        self.assertIsNone(verify_meaning(replace(task, max_chars=len(text)-1), text))

    def test_no_invalid_fixture_can_bypass_review(self):
        for case in CASES + REVIEW + unseen.CASES + PAIRS + MEANING:
            if not case.correct:
                with self.subTest(case=case.name):
                    self.assertIsNone(verify_meaning(case.task, case.draft))
                    self.assertNotEqual(hint_plan(case.task, case.draft)["strategy"], "A")

    def test_original_pairs_and_new_contrasts(self):
        original = unseen.evaluate(pairs=True)
        self.assertEqual(original["wording"]["routed"],
                         dict(valid=9, preserved=9, unnecessary_rewrites=0, blocked=0, invalid_preserved=0))
        self.assertEqual(original["summary"]["routed"]["steps"], 40)
        self.assertEqual(original["summary"]["routed"]["correct"], 18)
        for flags, kept, steps in [([], 6, 30), (["--templates"], 0, 44)]:
            with redirect_stdout(StringIO()) as output:
                self.assertEqual(cli.main(["unseen", "--meaning", "--json", *flags]), 0)
            report = json.loads(output.getvalue())
            self.assertEqual(report["api_calls"], 0)
            self.assertEqual(report["wording"]["routed"]["preserved"], kept)
            self.assertEqual(report["wording"]["routed"]["invalid_preserved"], 0)
            self.assertEqual(report["summary"]["routed"]["correct"], 14)
            self.assertEqual(report["summary"]["routed"]["steps"], steps)

    def test_unknown_paraphrase_defers_and_fixture_labels_do_not_steer_the_router(self):
        valid = next(c for c in MEANING if c.name == "unlisted-valid")
        self.assertTrue(valid.grade(valid.draft))
        self.assertIsNone(verify_meaning(valid.task, valid.draft))
        self.assertIn("rewrite", unseen.evaluate(valid.name)["cases"][0]["routed"]["trace"])
        profile = unseen.fit(unseen.TRAIN)
        for case in MEANING:
            flipped = replace(case, correct=not case.correct, name="blind")
            self.assertEqual(unseen.trial(case, profile, 5)["plan"],
                             unseen.trial(flipped, profile, 5)["plan"])
