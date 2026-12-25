"""Contract tests for the four-way benchmark. All API replies are simulated."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

from app.benchmark import benchmark, main, replay, run_case, summarize
from app.benchmark_cases import CASES
from app.critic import verify_hint
from tests.test_models import LocalTest, response
from app.usage import ModelError


def fixture(name):
    return next(case for case in CASES if case.name == name)


class BenchmarkTests(unittest.TestCase):
    def test_frozen_workload_and_independent_grade(self):
        self.assertEqual(len({c.name for c in CASES}), 60)
        self.assertEqual(len({c.task.goal for c in CASES}), 60)
        self.assertEqual(sum(c.correct for c in CASES), 20)
        for case in CASES:
            self.assertEqual(case.grade(case.draft), case.correct)
            self.assertTrue(case.grade(f"{case.task.key}: {case.task.action}"))
        paraphrase = fixture("tap-G")
        self.assertTrue(paraphrase.grade(paraphrase.draft))
        self.assertTrue(verify_hint(paraphrase.task, paraphrase.draft))

    def test_all_strategies_see_identical_first_draft(self):
        for case in CASES:
            rows = run_case(case)
            self.assertEqual([r.strategy for r in rows], list("ABCD"))
            self.assertEqual({r.first for r in rows}, {case.draft})
            self.assertEqual(rows[0].final, case.draft)
            self.assertFalse(rows[0].feedback)
            self.assertEqual(rows[3].feedback[:len(rows[2].feedback)], rows[2].feedback)
            self.assertFalse(any(r.work.calls for r in rows))

    def test_verification_catches_a_shared_blind_spot(self):
        a, b, c, d = run_case(fixture("extra-step-F"))
        self.assertFalse(a.success)
        self.assertTrue(b.approved_bad_draft)
        self.assertTrue(c.approved_bad_draft)
        self.assertTrue(d.revised and d.success)
        self.assertIsNone(summarize([c])["usd_per_success"])

    def test_unneeded_revision_counts_even_when_answer_stays_correct(self):
        a, b, c, d = run_case(fixture("reversed-G"))
        self.assertTrue(all(r.success for r in (a, b, c, d)))
        self.assertEqual(summarize([b])["unnecessary"], 0)
        self.assertEqual(summarize([d])["unnecessary"], 1)
        self.assertEqual(summarize([d])["regressions"], 0)

    def test_timing_repeats_count_once(self):
        case = fixture("compact-H")
        with patch("app.benchmark.run_case", wraps=run_case) as call:
            rows = list(replay(case))
        self.assertEqual(call.call_count, 5)
        self.assertEqual(len(rows), 4)

    def test_offline_report_is_paired_and_never_uses_credentials(self):
        with patch("app.benchmark.load_key") as load, redirect_stdout(StringIO()) as output:
            self.assertEqual(main(["--json"]), 0)
        load.assert_not_called()
        report = json.loads(output.getvalue())
        self.assertEqual(len(report["rows"]), 240)
        for arm, expected in zip("ABCD", (20, 40, 55, 60)):
            stats = report["summary"][arm]
            self.assertEqual(stats["successes"], expected)
            self.assertEqual(stats["tasks"], 60)
            self.assertEqual(stats["successes"] + stats["bad_deliveries"] + stats["withheld"], 60)
            self.assertEqual(stats["successes"], 20 + stats["fixed"] - stats["regressions"])
            self.assertGreaterEqual(stats["p95_ms"], stats["median_ms"])

    def test_unknown_case_cannot_start_live_work(self):
        with patch("app.benchmark.load_key") as load, redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                main(["--case", "unknown", "--live"])
        load.assert_not_called()


PASS = {"findings": [], "alternative": ""}


def objection(quote, fix):
    return {"findings": [{"category": "action", "quote": quote, "fix": fix}],
            "alternative": "F: switch view"}


class LiveBenchmarkTests(LocalTest):
    def test_three_shared_requests_and_standalone_costs(self):
        first = "F: switch view"
        self.send.side_effect = [response({"draft": first}), response(PASS), response(PASS)]
        with patch("app.benchmark.load_key", return_value="test-only"), \
                patch("app.benchmark.OpenAIRoles", return_value=self.roles), redirect_stdout(StringIO()) as out:
            self.assertEqual(main(["--live", "--json"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["actual_usage"]["api_calls"], 3)
        self.assertAlmostEqual(report["actual_usage"]["estimated_usd"], 0.00006)
        self.assertEqual([r["work"]["calls"] for r in report["rows"]], [1, 2, 2, 2])
        self.assertAlmostEqual(report["summary"]["D"]["usd_per_success"], 0.00004)
        requests = [json.loads(call.args[1]) for call in self.send.call_args_list]
        self.assertEqual([r["text"]["format"]["name"] for r in requests],
                         ["writer", "self_review", "reviewer"])
        goal = fixture("too-long-F").task.goal
        self.assertEqual(json.loads(requests[1]["input"]), {"goal": goal, "your_draft": first})
        self.assertEqual(json.loads(requests[2]["input"]), {"goal": goal, "draft": first})

    def test_six_request_bound_and_verifier_veto(self):
        bad = "Press F."
        self.send.side_effect = [
            response({"draft": bad}), response(objection(bad, "Add action")),
            response(objection(bad, "State the action")),
            response({"draft": "F: switch view"}), response({"draft": "F: switch view"}),
            response({"draft": bad}),
        ]
        a, b, c, d = run_case(fixture("too-long-F"), self.roles)
        self.assertEqual(self.meter.requests, 6)
        self.assertFalse(a.success)
        self.assertTrue(b.success and c.success)
        self.assertFalse(d.delivered)
        self.assertEqual(summarize([d])["withheld"], 1)
        self.assertEqual(summarize([d])["successes"], 0)
        self.assertEqual(summarize([d])["bad_deliveries"], 0)

    def test_mistaken_review_can_introduce_a_regression(self):
        self.send.side_effect = [
            response({"draft": "F: switch view"}), response(PASS),
            response(dict(objection("F", "Change the key"), alternative="X: switch view")),
            response({"draft": "X: switch view"}),
        ]
        _, _, c, d = run_case(fixture("too-long-F"), self.roles)
        self.assertEqual(self.meter.requests, 4)  # C and D share identical writer input.
        self.assertEqual(summarize([c])["regressions"], 1)
        self.assertTrue(c.delivered)
        self.assertFalse(d.delivered)
        self.assertEqual(c.final, d.final)

    def test_refuse_partial_comparison_before_generation(self):
        self.meter.reserve("previous")
        with self.assertRaisesRegex(ModelError, "six"):
            benchmark(self.roles)
        self.send.assert_not_called()

    def test_broken_response_returns_cost_without_a_leaderboard(self):
        self.send.return_value = response({"draft": ""})
        with patch("app.benchmark.load_key", return_value="test-only"), \
                patch("app.benchmark.OpenAIRoles", return_value=self.roles), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            self.assertEqual(main(["--live"]), 3)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("API requests: 1", err.getvalue())
