"""Keep routing blind to held-out labels and measure only work actually done."""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
import json
import re
import unittest
from unittest.mock import patch

from app import cli, routing, unseen
from app.benchmark import run_case
from app.benchmark_cases import CASES as ORIGINAL
from app.compare import CASES as REVIEW
from app.routing_eval import TRAIN, fit
from app.team import Task
from app.unseen_cases import CASES


def shape(case):
    """Strip the answer slots so changing a key alone cannot count as new wording."""
    text = re.sub(rf"\b{case.task.key}\b", "<key>", case.draft)
    return re.sub(rf"\b{case.task.action}\b", "<action>", text, flags=re.I).casefold()


class UnseenRoutingTests(unittest.TestCase):
    def test_goals_and_wording_are_separate_from_training(self):
        self.assertEqual(len(TRAIN), 36)
        self.assertEqual(len({c.name for c in CASES}), 32)
        self.assertEqual(len({c.task.goal for c in CASES}), 8)
        for field in ("key", "action", "goal"):
            self.assertTrue({getattr(c.task, field) for c in CASES}.isdisjoint(
                getattr(c.task, field) for c in ORIGINAL + REVIEW))
        known = {shape(c) for c in TRAIN}
        new = [c for c in CASES if not c.name.endswith("-control")]
        self.assertEqual(len(new), 24)
        self.assertEqual(len({shape(c) for c in new}), 24)
        for case in CASES:
            self.assertEqual(shape(case) in known, case.name.endswith("-control"), case.name)
            self.assertEqual(case.task.max_revisions, 1)
            self.assertTrue(case.grade(f"{case.task.key}: {case.task.action}"))

    def test_changing_hidden_labels_or_names_cannot_change_the_plan(self):
        profile = fit(TRAIN)
        for case in CASES:
            flipped = replace(case, name="blind", correct=not case.correct)
            before = unseen.trial(case, profile, 5)
            after = unseen.trial(flipped, profile, 5)
            self.assertEqual(before["plan"], after["plan"])
            self.assertNotEqual(before["outcomes"]["A"]["status"], after["outcomes"]["A"]["status"])

    def test_selection_precedes_execution_and_never_reads_local_history(self):
        events = []

        def select(*args, **kwargs):
            events.append("plan")
            return routing.hint_plan(*args, **kwargs)

        def run(*args):
            events.append(args[-1])
            return routing.run_hint(*args)

        with patch("app.routing.load_profile", side_effect=AssertionError), \
                patch("app.unseen.hint_plan", side_effect=select), \
                patch("app.unseen.run_hint", side_effect=run):
            report = unseen.evaluate("map-repeat")
        self.assertEqual(events, ["plan", "A", "B", "C", "D"])
        self.assertEqual(report["api_calls"], 0)
        self.assertEqual(report["cases"][0]["cheapest"], ["D"])

    def test_each_baseline_matches_the_original_benchmark(self):
        report = unseen.evaluate()
        for case, row in zip(CASES, report["cases"], strict=True):
            self.assertEqual(row["name"], case.name)
            for ref in run_case(case):
                outcome = row["outcomes"][ref.strategy]
                self.assertEqual(outcome["answer"], ref.final)
                self.assertEqual(outcome["status"] == "correct", ref.success)
                self.assertEqual(outcome["steps"], len(outcome["trace"]))
                self.assertLessEqual(outcome["steps"], routing.CEILING[ref.strategy])
            self.assertEqual(row["routed"], row["outcomes"][row["plan"]["strategy"]])

    def test_report_and_splits(self):
        report = unseen.evaluate()
        self.assertEqual((report["goals"], report["drafts"]), (8, 32))
        baseline = Counter(r["plan"]["profile_strategy"] for r in report["cases"])
        self.assertEqual(baseline, {"A": 8, "B": 6, "C": 5, "D": 13})
        self.assertEqual(report["choices"], {"A": 16, "B": 5, "C": 5, "D": 6})
        self.assertEqual(sum(r["profile_extra_steps"] for r in report["cases"]), 36)
        self.assertEqual(report["extra_steps"], 6)
        self.assertEqual(report["splits"]["new"]["drafts"], 24)
        self.assertEqual(report["splits"]["new"]["summary"]["profile"]["steps"], 98)
        self.assertEqual(report["splits"]["new"]["summary"]["routed"]["steps"], 68)
        self.assertEqual(report["splits"]["familiar"]["drafts"], 8)
        for name, correct, steps in [("A", 16, 32), ("B", 21, 70), ("C", 29, 80),
                                     ("D", 32, 144), ("profile", 32, 106), ("routed", 32, 76)]:
            self.assertEqual(report["summary"][name],
                             dict(correct=correct, wrong=32-correct, withheld=0, blocked=0, steps=steps))

    def test_no_cheaper_substitution_or_hidden_work_under_tight_budgets(self):
        for budget in range(1, 6):
            report = unseen.evaluate(max_steps=budget)
            for row in report["cases"]:
                for name, result in row["outcomes"].items():
                    blocked = routing.CEILING[name] > budget
                    self.assertEqual(result["status"] == "blocked", blocked)
                    self.assertLessEqual(result["steps"], budget)
                    if blocked:
                        self.assertEqual(result["trace"], [])
                        self.assertIsNone(result["answer"])
                self.assertEqual(row["routed"]["status"] == "blocked", row["plan"]["ceiling"] > budget)
        with patch("app.unseen.run_hint", wraps=routing.run_hint) as run:
            single = unseen.evaluate("map-repeat", 3)["cases"][0]
        self.assertEqual([call.args[-1] for call in run.call_args_list], ["A", "B", "C"])
        self.assertEqual(single["cheapest"], [])
        self.assertIsNone(single["extra_steps"])
        limited = unseen.evaluate(max_steps=3)["summary"]
        self.assertEqual(limited["profile"]["blocked"], 13)
        self.assertEqual(limited["routed"]["blocked"], 6)

    def test_incorrect_rewrite_can_be_withheld(self):
        with patch("app.routing.offline_revision", return_value="Still wrong."):
            row = unseen.evaluate("map-repeat")["cases"][0]
        self.assertEqual(row["routed"]["status"], "withheld")
        self.assertIsNone(row["routed"]["answer"])
        self.assertEqual(row["cheapest"], [])

    def test_new_signals_and_no_evidence(self):
        task = Task("L", "show or hide panel")
        with patch("app.routing.review_hint", side_effect=AssertionError), \
                patch("app.routing.verify_hint", side_effect=AssertionError):
            plan = routing.hint_plan(task, "Press L twice to show or hide panel.")
            self.assertEqual(plan["strategy"], "D")
            self.assertTrue(plan["uses_verifier"])
            self.assertEqual(plan["training_cases"], 9)
            for cue in ("Possibly", "Don't", "Avoid"):
                draft = f"{cue} press L to show or hide panel."
                plan = routing.hint_plan(task, draft)
                self.assertEqual(plan["strategy"], "C")
                self.assertIn(cue, plan["signal"])
        profile = fit(TRAIN)
        profile["standard"]["wins"] = dict.fromkeys(routing.CEILING, 0)
        with self.assertRaisesRegex(ValueError, "No strategy succeeded"):
            routing.hint_plan(task, "L: show or hide panel", profile=profile)


class CommandTests(unittest.TestCase):
    def invoke(self, *args, status=0):
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            self.assertEqual(cli.main(args), status, err.getvalue())
        return out.getvalue()

    def test_trace_runs_one_route_and_preview_runs_none(self):
        args = ["run", "--draft", "Tap F1 twice to show or hide map.",
                "--key", "F1", "--action", "show or hide map"]
        with patch("app.route.run_hint", wraps=routing.run_hint) as run:
            plan = json.loads(self.invoke(*args, "--plan"))
            blocked = json.loads(self.invoke(*args, "--trace", "--max-steps", "3", status=2))
            self.assertIsNone(blocked["result"])
            self.assertEqual(blocked["plan"]["strategy"], "D")
            run.assert_not_called()
            trace = json.loads(self.invoke(*args, "--trace"))
            self.assertEqual(trace["plan"], plan)
            self.assertEqual(trace["result"]["trace"], ["draft", "critic", "verify", "rewrite", "recheck"])
            self.assertEqual(trace["result"]["answer"], "Press F1 to show or hide map.")
            self.assertNotIn("correct", trace["result"])
            run.assert_called_once()

    def test_cli_details_and_limits(self):
        report = json.loads(self.invoke("unseen", "--case", "map-once", "--json"))
        self.assertEqual(report["cases"][0]["profile_extra_steps"], 4)
        self.assertEqual(report["cases"][0]["extra_steps"], 0)
        self.assertIn("draft -> critic", self.invoke("unseen", "--case", "panel-question"))
        self.assertIn("blocked before execution", self.invoke("unseen", "--case", "map-repeat",
                                                              "--max-steps", "3"))
        self.invoke("run", "Test API", "--trace", status=2)
        for args in [("unseen", "--case", "unknown"), ("unseen", "--max-steps", "0"),
                     ("run", "--draft", "Press J.", "--plan", "--trace")]:
            with self.assertRaises(SystemExit) as stop:
                self.invoke(*args)
            self.assertEqual(stop.exception.code, 2)

    def test_new_portfolio_and_interface_requests_respect_domain_limits(self):
        goal = "Plan a student portfolio with contact, project cards and keyboard navigation"
        for args, expected in [(("--max-calls", "3"), "solo"), (("--workers", "1"), "sequential"),
                               (("--workers", "3"), "parallel")]:
            self.assertEqual(json.loads(self.invoke("run", goal, "--plan", *args))["strategy"], expected)
        self.assertEqual(json.loads(self.invoke("run", "Review the API contract", "--plan"))["strategy"],
                         "contract")
        self.invoke("run", "Execute the integration tests", "--static-only", "--plan", status=2)
        self.invoke("run", goal + " and deploy the API", "--plan", status=2)
