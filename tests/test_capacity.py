"""Matched delegation workloads and conservation of both branch budgets."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

from app import capacity, cli
from app.delegation import Limits, delegate, quotas, share
from tests.test_delegation import request, solve


class BranchBudgets(unittest.TestCase):
    def test_reserve_decisions_and_synthesis_together(self):
        demand = lambda objective: 2 if objective == "busy" else 0
        self.assertEqual(quotas(["idle", "busy"], 2, 3), [(1, 2), (1, 1)])
        self.assertEqual(quotas(["idle", "busy"], 2, 3, demand), [(0, 0), (2, 3)])
        self.assertEqual(quotas(["busy", "busy"], 2, 3, demand), [(2, 3), (0, 0)])
        for agents, calls in ((2, 2), (1, 3)):
            self.assertEqual(quotas(["idle", "busy"], agents, calls, demand),
                             quotas(["idle", "busy"], agents, calls))

    def test_default_shares_and_conservation_including_bad_predictions(self):
        for size in (1, 2, 3):
            for slots in range(9):
                for calls in range(13):
                    tasks = list(range(size))
                    self.assertEqual(quotas(tasks, slots, calls),
                                     [(share(slots, size, i), share(calls, size, i)) for i in tasks])
                    for predict in (lambda i: i, lambda i: 2, lambda i: 500):
                        parts = quotas(tasks, slots, calls, predict)
                        self.assertTrue(all(a >= 0 and c >= 0 for a, c in parts))
                        self.assertEqual(tuple(map(sum, zip(*parts))), (slots, calls))
        for invalid in (-1, 1.5, True, "2"):
            with self.assertRaises(ValueError):
                quotas(["task"], 2, 3, lambda _: invalid)

    def test_greedy_nested_provider_cannot_overspend_with_wrong_prediction(self):
        def greedy(goal, role, available, reports):
            if available:
                return request(*[("Child", goal + str(i)) for i in range(available)])
            return solve("done")

        for agents, calls in ((1, 64), (32, 1), (7, 7), (13, 17), (32, 64)):
            limits = Limits(max_agents=agents, max_calls=calls, max_depth=8)
            result = delegate("Root", greedy, limits, workers=3, demand=lambda goal: 2)
            self.assertLessEqual(result["agents"], agents)
            self.assertLessEqual(result["calls"], calls)
            self.assertLessEqual(result["peak_active"], 3)


class CapacityComparison(unittest.TestCase):
    def test_frozen_matrix_and_accounting(self):
        with patch("app.delegate.load_key", side_effect=AssertionError):
            report = capacity.benchmark()
        self.assertEqual((report["tasks"], report["api_calls"]), (28, 0))
        self.assertEqual(len({(c["brief"], c["budget"]) for c in report["cases"]}), 28)
        for case in report["cases"]:
            limits = case["limits"]
            for path, row in case["outcomes"].items():
                with self.subTest(case=case["brief"], budget=case["budget"], path=path):
                    self.assertEqual(row["agents"] + row["agents_left"], limits["max_agents"])
                    self.assertEqual(row["calls"] + row["calls_left"], limits["max_calls"])
                    self.assertGreaterEqual(min(row["agents_left"], row["calls_left"]), 0)
                    self.assertEqual(row["answer"], case["expected"])
                    self.assertTrue(row["correct"])
                    self.assertNotIn("median_ms", row)
        for name, s in report["summary"].items():
            expected = (18, 104, 142, 20, 10) if name == "even" else (28, 124, 172, 40, 0)
            self.assertEqual((s["matched"], s["agents"], s["calls"],
                              s["specialists"], s["stranded_pairs"]), expected)

    def test_equal_output_can_hide_different_work(self):
        paths = capacity.run_case("interface", "tight")["outcomes"]
        self.assertEqual(len({r["answer"] for r in paths.values()}), 1)
        self.assertFalse(paths["even"]["matched"])
        self.assertEqual((paths["even"]["agents_left"], paths["even"]["calls_left"]), (2, 3))
        self.assertTrue(paths["planned"]["matched"])
        self.assertEqual(paths["planned"]["branches"][1]["specialists"],
                         ["Layout designer", "Accessibility reviewer"])

    def test_no_need_or_insufficient_budget_is_not_stranded(self):
        for brief, budget in (("simple", "default"), ("both", "small"), ("both", "full")):
            for row in capacity.run_case(brief, budget)["outcomes"].values():
                self.assertEqual(row["stranded_pairs"], 0)
                self.assertTrue(row["matched"])

    def test_remainder_depends_on_assignment_order_not_worker_count(self):
        for workers in (2, 4, 8):
            first = capacity.run_case("content", "remainder", workers)["outcomes"]["even"]
            last = capacity.run_case("interface", "remainder", workers)["outcomes"]["even"]
            self.assertEqual((first["stranded_pairs"], last["stranded_pairs"]), (0, 1))
            self.assertEqual(last["workers"], workers)

    def test_workload_checks_roles_and_objectives_even_with_equal_counts(self):
        node = dict(id="first", role="Writer", objective="Draft", calls=1, children=[])
        original = capacity.workload(node)
        self.assertEqual(original, capacity.workload(dict(node, id="second")))
        for change in (dict(role="Editor"), dict(objective="Rewrite"), dict(calls=2)):
            self.assertNotEqual(original, capacity.workload(dict(node, **change)))

    def test_timing_only_compares_equal_work_and_counts_each_case_once(self):
        with patch("app.capacity.sleep"), patch("app.capacity.delegate", wraps=delegate) as calls:
            report = capacity.benchmark("interface", "tight", delay_ms=1)
        self.assertEqual((calls.call_count, report["tasks"], report["repeats"]), (9, 1, 3))
        paths = report["cases"][0]["outcomes"]
        self.assertNotIn("saved_ms", paths["even"])
        self.assertIn("saved_ms", paths["planned"])
        self.assertEqual(report["summary"]["planned"]["calls"], 7)

    def test_cli_json_help_and_invalid_options(self):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(["capacity", "--brief", "both", "--budget", "full", "--json"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["summary"]["planned"]["specialists"], 4)
        for args in (["--delay-ms", "1"], ["--workers", "1"], ["--workers", "9"], ["--live"],
                     ["--brief", "simple", "--budget", "full", "--delay-ms", "101"]):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as stop:
                cli.main(["capacity", *args])
            self.assertEqual(stop.exception.code, 2)
