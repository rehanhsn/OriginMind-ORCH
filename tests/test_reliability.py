"""Exercise the confidence policy separately from its calibration examples."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest

from app import cli, confidence, reliability
from app.routing import StepLimit, hint_plan
from app.routing_eval import TRAIN
from app.team import Task
from app.unseen_cases import CASES, PAIRS, MEANING


class ConfidenceTests(unittest.TestCase):
    def test_separate_goals_and_smoothed_observations(self):
        evaluation = TRAIN + CASES + PAIRS + MEANING
        examples = list(confidence.examples())
        self.assertEqual(len(examples), 35)
        self.assertFalse({c.task.goal for c in examples} & {c.task.goal for c in evaluation})
        estimate = confidence.estimate(Task("M", "show or hide map"), "Toggle map with M.")
        self.assertEqual(estimate["group"], "equivalent")
        self.assertEqual(estimate["samples"], 5)
        self.assertAlmostEqual(estimate["probability"], 6 / 7)
        self.assertEqual(confidence.calibration()["unrecognized"], (5, 20))

    def test_probability_scores_on_hand_calculated_sample(self):
        prediction = dict(group="test", probability=0.75)
        scores = confidence.score([(prediction, True), (prediction, False)])
        self.assertEqual(scores["brier"], 0.3125)
        self.assertEqual(scores["calibration_error"], 0.25)
        with self.assertRaises(ValueError):
            confidence.score([])

    def test_uncertain_hints_cannot_bypass_verification(self):
        for text in ("Press J twice to jump.", "Perhaps J will jump.", "Hit K to jump."):
            with self.subTest(text=text):
                self.assertEqual(hint_plan(Task(), text, min_confidence=0)["strategy"], "D")
                with self.assertRaises(StepLimit):
                    hint_plan(Task(), text, max_steps=3, min_confidence=0.8)
        task = Task("S", "save document")
        draft = "Press S to store the document."
        self.assertEqual(hint_plan(task, draft, min_confidence=0.8)["strategy"], "A")
        self.assertEqual(hint_plan(task, draft, min_confidence=0.9)["strategy"], "D")

    def test_cli_reports_evidence_and_withholds_on_tight_budget(self):
        args = ["run", "--draft", "Use J twice to jump.", "--adaptive", "--trace"]
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(args), 0)
        row = json.loads(out.getvalue())
        self.assertEqual(row["plan"]["confidence"]["samples"], 20)
        self.assertEqual(row["result"]["trace"][-1], "recheck")
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(args + ["--max-steps", "2"]), 2)
        self.assertIsNone(json.loads(out.getvalue())["result"])
        for value in ("-1", "1.1", "nan"):
            with redirect_stderr(StringIO()):
                self.assertEqual(cli.main(["run", "--draft", "J: jump", "--min-confidence", value]), 2)

    def test_comparison_is_repeatable_except_for_timing(self):
        for _ in range(2):
            data = reliability.compare(CASES + PAIRS + MEANING)
            self.assertEqual(data["drafts"], 64)
            self.assertEqual(data["calibration"]["samples"], 64)
            self.assertEqual(data["api_calls"], 0)
            for policy, rewrites in (("templates", 8), ("meaning", 1), ("adaptive", 1)):
                row = data["summary"][policy]
                self.assertEqual(row["correct"], 64)
                self.assertEqual(row["kept_invalid"], 0)
                self.assertEqual(row["unnecessary_rewrites"], rewrites)
                self.assertGreaterEqual(row["elapsed_ms"], 0)
        self.assertGreater(data["summary"]["adaptive"]["checks"], data["summary"]["meaning"]["checks"])

    def test_check_flag_exits_nonzero_without_hiding_blocked_results(self):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(["reliability", "--max-steps", "1", "--check", "--json"]), 1)
        data = json.loads(out.getvalue())
        self.assertFalse(data["passed"])
        self.assertGreater(data["summary"]["adaptive"]["blocked"], 0)
        self.assertEqual(data["summary"]["adaptive"]["wrong"], 0)
