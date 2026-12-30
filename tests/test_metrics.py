"""Run metrics use test clocks and simulated responses, never a real account."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import cli, metrics
from app.usage import Budget, Meter, ModelError, RESERVE, USD, Usage, active_run
from tests.test_models import LocalTest, response


class MetricsTests(unittest.TestCase):
    def call(self, *args, code=0):
        with redirect_stderr(StringIO()) as err, redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(["--metrics-json", *args]), code)
        self.assertIsNone(active_run.get())
        return json.loads(out.getvalue()), json.loads(err.getvalue().splitlines()[-1])

    def test_command_and_stage_times_have_separate_boundaries(self):
        with patch("app.metrics.perf_counter_ns", side_effect=[0, 100, 2_000_100, 3_000_000]), \
                redirect_stderr(StringIO()) as err:
            with metrics.measure("run", as_json=True):
                self.assertEqual(metrics.timed("routing", sum, [1, 2]), 3)
        data = json.loads(err.getvalue())
        self.assertEqual(data["elapsed_ms"], 3)
        self.assertEqual(data["stages"], {"routing": {"calls": 1, "elapsed_ms": 2}})

    def test_offline_counts_only_executed_strategies(self):
        with patch("app.usage.sqlite3.connect", side_effect=AssertionError):
            result, data = self.call("unseen", "--case", "map-repeat", "--max-steps", "3", "--json")
        self.assertEqual(result["cases"][0]["routed"]["status"], "blocked")
        self.assertEqual(set(data["stages"]), {"routing", "A", "B", "C"})
        for field in ("api_calls", "total_tokens", "estimated_usd", "reserved_usd"):
            self.assertEqual(data[field], 0)

    def test_preview_and_failure_do_not_charge_execution(self):
        args = ["run", "--draft", "Press J twice to jump."]
        _, preview = self.call(*args, "--plan")
        stopped, failed = self.call(*args, "--trace", "--max-steps", "1", code=2)
        self.assertIsNone(stopped["result"])
        for report in (preview, failed):
            self.assertEqual(list(report["stages"]), ["routing"])
            self.assertNotIn("Press J", json.dumps(report))
        _, executed = self.call(*args, "--trace")
        self.assertEqual(set(executed["stages"]), {"routing", "execution"})

    def test_shared_suite_counts_are_physical(self):
        report, data = self.call("project-routing", "--case", "checkout", "--json")
        runs = {name: row["calls"] for name, row in data["stages"].items()}
        self.assertEqual(runs.pop("routing"), 1)
        self.assertEqual(runs, dict(baseline=1, trial=3, grading=1))
        self.assertEqual(sum(runs.values()), report["suite_runs"])

    def test_parallel_workers_share_the_meter_and_count_each_receipt_once(self):
        with TemporaryDirectory() as temp, redirect_stderr(StringIO()) as err:
            with metrics.measure("delegate", as_json=True):
                meter = Meter(Path(temp) / "calls.db")

                def work(role):
                    ticket = meter.reserve(role)
                    meter.settle(ticket, Usage(100, 20, 30, 10))

                with ThreadPoolExecutor(max_workers=3) as pool:
                    list(pool.map(work, ["delegate", "delegate", "synthesis"]))
        data = json.loads(err.getvalue())
        self.assertEqual(data["api_calls"], 3)
        self.assertEqual(data["total_tokens"], 360)
        self.assertEqual(data["cached_input_tokens"], 90)
        self.assertEqual(data["cache_write_tokens"], 30)
        self.assertEqual(data["estimated_usd"], 52_650 / USD)
        self.assertEqual(data["roles"]["delegate"]["estimated_usd"], 35_100 / USD)
        self.assertEqual(data["roles"]["synthesis"]["api_calls"], 1)

    def test_unconfirmed_and_over_budget_usage_stay_distinct(self):
        with TemporaryDirectory() as temp, redirect_stderr(StringIO()) as err:
            meter = Meter(Path(temp) / "calls.db", Budget(requests=2))
            with metrics.measure("team", as_json=True):
                meter.reserve("critic")
                ticket = meter.reserve("writer")
                with self.assertRaises(ModelError):
                    meter.settle(ticket, Usage(0, 3000))
                with self.assertRaises(ModelError):
                    meter.reserve("never_sent")
        data = json.loads(err.getvalue())
        self.assertEqual(data["api_calls"], 2)
        self.assertEqual(data["unconfirmed_calls"], 1)
        self.assertEqual(data["reserved_usd"], RESERVE / USD)
        self.assertEqual(data["estimated_usd"], 0.0015)
        self.assertNotIn("never_sent", data["roles"])

    def test_opt_in_text_and_parser_error_preserve_cli_behavior(self):
        with redirect_stderr(StringIO()) as err, redirect_stdout(StringIO()):
            cli.main(["--metrics", "unseen", "--case", "map-repeat"])
            self.assertIn("Estimated API cost $0.000000000", err.getvalue())
        with redirect_stderr(StringIO()) as err, self.assertRaises(SystemExit) as stop:
            cli.main(["--metrics-json", "unseen", "--case", "bad"])
        self.assertEqual(stop.exception.code, 2)
        self.assertEqual(json.loads(err.getvalue().splitlines()[-1])["api_calls"], 0)
        self.assertIsNone(active_run.get())


class SimulatedUsageTests(LocalTest):
    def benchmark(self, replies, code):
        self.send.side_effect = replies
        with patch("app.benchmark.load_key", return_value="test-only"), \
                patch("app.benchmark.OpenAIRoles", return_value=self.roles), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            self.assertEqual(cli.main(["--metrics-json", "benchmark", "--live", "--json"]), code)
        data = json.loads(err.getvalue().splitlines()[-1])
        self.assertNotIn("test-only", json.dumps(data))
        self.assertNotIn("switch view", json.dumps(data))
        return out.getvalue(), data

    def test_actual_cost_excludes_duplicate_strategy_charges(self):
        ok = response(dict(findings=[], alternative=""))
        out, data = self.benchmark([response(dict(draft="F: switch view")), ok, ok], 0)
        report = json.loads(out)
        self.assertEqual(sum(row["work"]["calls"] for row in report["rows"]), 7)
        self.assertEqual(data["api_calls"], 3)
        self.assertEqual(data["total_tokens"], 360)
        self.assertEqual(data["estimated_usd"], 0.00006)
        for key, value in report["actual_usage"].items():
            self.assertEqual(data[key], value)

    def test_failed_second_call_keeps_the_first_charge_and_second_reservation(self):
        _, data = self.benchmark([response(dict(draft="F: switch view")), {}], 3)
        self.assertEqual(data["api_calls"], 2)
        self.assertEqual(data["estimated_usd"], 0.00002)
        self.assertEqual(data["roles"]["self_review"]["reserved_usd"], 0.001)
        self.assertEqual(data["total_tokens"], 120)
