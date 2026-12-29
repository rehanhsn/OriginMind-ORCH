"""Check the marginal effect of a critic with matched drafts and independent grades."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

from app import benchmark, cli, compare
from app.benchmark_cases import CASES as ORIGINAL
from app.critic import verify_hint
from app.routing_eval import TRAIN, TEST


def fixture(name):
    return next(case for case in compare.CASES if case.name == name)


class ReviewComparison(unittest.TestCase):
    def test_new_workload_never_enters_training_or_the_original_benchmark(self):
        cases = compare.CASES
        self.assertEqual(len(cases), 24)
        self.assertEqual(len({c.name for c in cases}), len(cases))
        self.assertEqual(sum(c.correct for c in cases), 8)
        self.assertEqual(len({c.task.goal for c in cases}), len(cases))
        self.assertEqual(len(ORIGINAL), 60)
        for old in (ORIGINAL, TRAIN, TEST):
            for field in ("key", "action", "goal"):
                self.assertTrue({getattr(c.task, field) for c in cases}.isdisjoint(
                    getattr(c.task, field) for c in old))
        for c in cases:
            self.assertEqual(c.task.max_revisions, 1)
            self.assertTrue(c.grade(f"{c.task.key}: {c.task.action}"))

    def test_critic_and_combined_paths_match_original_execution(self):
        for case in compare.CASES:
            outcomes = compare.run_case(case)["outcomes"]
            _, _, critic, both = benchmark.run_case(case)
            for name, reference in (("critic", critic), ("verify+critic", both)):
                with self.subTest(name=name, case=case.name):
                    r = outcomes[name]
                    self.assertEqual(r["final"], reference.final)
                    self.assertEqual(r["delivered"], reference.delivered)
                    self.assertEqual(r["success"], reference.success)
                    self.assertEqual(r["review"] + r["failures"], reference.feedback)

    def test_matched_decisions_with_only_one_rewrite_per_arm(self):
        case = fixture("never")
        with patch("app.compare.offline_revision", wraps=compare.offline_revision) as writer, \
                patch("app.compare.review_hint", wraps=compare.review_hint) as reviewer:
            outcomes = compare.run_case(case)["outcomes"]
        self.assertEqual(writer.call_count, 4)
        self.assertEqual(reviewer.call_count, 3)
        for call in writer.call_args_list + reviewer.call_args_list:
            self.assertEqual(call.args, (case.task, case.draft))
        for gate in ("literal", "verify"):
            self.assertFalse(outcomes[gate]["review"])
            self.assertEqual(outcomes[gate]["failures"], outcomes[gate + "+critic"]["failures"])
            self.assertEqual(outcomes["critic"]["review"], outcomes[gate + "+critic"]["review"])
        self.assertFalse(outcomes["literal"]["success"])
        self.assertTrue(outcomes["literal+critic"]["success"])

    def test_correct_paraphrase_is_scored_separately_from_format(self):
        case = fixture("with-key")
        self.assertTrue(verify_hint(case.task, case.draft))
        r = compare.run_case(case)
        self.assertTrue(r["initially_correct"])
        self.assertTrue(r["outcomes"]["critic"]["success"])
        self.assertFalse(r["outcomes"]["critic"]["revised"])
        self.assertTrue(r["outcomes"]["verify"]["revised"])

    def test_extra_instruction_can_fool_critic_and_literal_gate(self):
        outcomes = compare.run_case(fixture("hold"))["outcomes"]
        for path in ("critic", "literal", "literal+critic"):
            self.assertTrue(outcomes[path]["delivered"])
            self.assertFalse(outcomes[path]["success"])
        self.assertTrue(outcomes["verify"]["success"])

    def test_failed_recheck_withholds_even_when_original_grade_is_good(self):
        case = fixture("use-item")
        with patch("app.compare.offline_revision", return_value="Bad rewrite"):
            report = compare.compare(case.name)
        s = report["summary"]
        self.assertEqual(s["verify"]["successes"], 1)
        self.assertEqual(s["critic"]["bad_deliveries"], 1)
        for gate in ("literal", "verify"):
            row = s[gate + "+critic"]
            self.assertEqual((row["tasks"], row["successes"], row["withheld"]), (1, 0, 1))
            self.assertEqual((row["checks"], row["regressions"]), (2, 1))
            self.assertEqual(report["adding_critic"][gate]["losses"], [case.name])
            self.assertTrue(report["cases"][0]["outcomes"][gate + "+critic"]["recheck"])

    def test_grader_never_changes_the_decision(self):
        from dataclasses import replace
        case = fixture("direct")
        original = compare.run_case(case)
        flipped = compare.run_case(replace(case, correct=False))
        for name, result in original["outcomes"].items():
            self.assertTrue(result["success"])
            self.assertEqual(dict(result, success=False), flipped["outcomes"][name])

    def test_paired_totals_and_work_counts(self):
        report = compare.compare()
        expected = {
            "verify": (24, 0, 44, 20),
            "critic": (20, 24, 0, 15),
            "verify+critic": (24, 24, 46, 22),
            "literal": (12, 0, 28, 4),
            "literal+critic": (20, 24, 39, 15),
        }
        self.assertEqual(set(expected), set(report["summary"]))
        for name, s in report["summary"].items():
            self.assertEqual((s["successes"], s["reviews"], s["checks"], s["rewrites"]), expected[name])
            self.assertEqual(s["successes"] + s["bad_deliveries"] + s["withheld"], 24)
            self.assertEqual(s["successes"], 8 + s["fixed"] - s["regressions"])
        effects = report["adding_critic"]
        self.assertEqual(effects["verify"]["ties"], 24)
        self.assertEqual(effects["verify"]["extra_rewrites"], ["use-item", "two-verbs"])
        self.assertEqual(len(effects["literal"]["gains"]), 8)
        self.assertEqual(effects["literal"]["losses"], [])
        self.assertEqual(effects["literal"]["ties"], 16)

    def test_cli_reproducible_offline_and_single_case(self):
        with patch("app.benchmark.load_key", side_effect=AssertionError):
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(cli.main(["compare", "--json"]), 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report, json.loads(json.dumps(compare.compare())))
            self.assertEqual(report["api_calls"], 0)
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(cli.main(["compare", "--case", "never"]), 0)
            self.assertIn("Never press U", out.getvalue())
            self.assertIn("literal+critic | correct", out.getvalue())
            for args in (["--case", "extra-step-F"], ["--live"]):
                with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as stop:
                    cli.main(["compare", *args])
                self.assertEqual(stop.exception.code, 2)
