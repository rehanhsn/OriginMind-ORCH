"""Concurrency checks use synchronization events instead of speed thresholds."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Event
from time import sleep
import unittest

from app.delegate import DEFAULT_GOAL, OpenAIDelegate, main, offline
from app.delegation import Limits, delegate
from tests.test_delegation import request, solve
from tests.test_models import response
from app.usage import Budget, Meter, ModelError, Usage


class ParallelTests(unittest.TestCase):
    def test_reverse_completion_keeps_assignment_order(self):
        started = Barrier(2, timeout=3)
        finished = Event()
        order = []

        def decide(goal, role, capacity, reports):
            if reports:
                return solve(" ".join(r["answer"] for r in reports))
            if role == "Coordinator":
                return request(("A", "First"), ("B", "Second"))
            # B may be scheduled first. Both calls must be active before either returns.
            started.wait()
            if role == "A":
                self.assertTrue(finished.wait(3))
            order.append(role)
            if role == "B":
                finished.set()
            return solve(role)

        result = delegate("Goal", decide, workers=2)
        self.assertEqual(order, ["B", "A"])
        self.assertEqual(result["tree"]["answer"], "A B")
        self.assertEqual(result["peak_active"], 2)
        self.assertEqual(result["calls"], 4)

    def test_nested_branches_share_workers_and_parents_wait_outside_pool(self):
        together = Barrier(2, timeout=3)

        def decide(goal, role, capacity, reports):
            if reports:
                return solve("".join(r["answer"] for r in reports))
            if role == "Coordinator":
                return request(("A", "First"), ("B", "Second"))
            if role in ("A", "B"):
                return request((role + "1", goal + " child"), (role + "2", goal + " helper"))
            together.wait()
            return solve(role)

        result = delegate("Root", decide, workers=2)
        self.assertEqual(result["tree"]["answer"], "A1A2B1B2")
        self.assertEqual((result["calls"], result["peak_active"]), (10, 2))

    def test_failure_drains_inflight_and_skips_synthesis(self):
        started, drained = Event(), Event()
        calls = []

        def decide(goal, role, capacity, reports):
            calls.append(role)
            if role == "Coordinator":
                return request(("A", "One"), ("B", "Two"), ("C", "Three"))
            if role == "A":
                self.assertTrue(started.wait(3))
                raise ModelError("failed child")
            started.set()
            sleep(0.05)
            drained.set()
            return solve("done")

        with self.assertRaisesRegex(ModelError, "failed child"):
            delegate("Root", decide, workers=2)
        self.assertTrue(drained.is_set())
        self.assertEqual(calls.count("Coordinator"), 1)

    def test_openai_adapter_overlaps_mock_requests_and_accounts_for_all_calls(self):
        together = Barrier(2, timeout=3)

        def send(key, body):
            data = json.loads(json.loads(body)["input"])
            if data["reports"]:
                return response(solve("Combined"))
            if data["role"] == "Coordinator":
                return response(request(("One", "Write"), ("Two", "Review")))
            together.wait()
            return response(solve(data["role"]))

        with TemporaryDirectory() as temp:
            meter = Meter(Path(temp) / "usage.sqlite3")
            client = OpenAIDelegate("test-only", meter=meter, send=send)
            result = delegate("Goal", client.decide, Limits(max_calls=4), workers=2)
            self.assertEqual(result["tree"]["answer"], "Combined")
            self.assertEqual((meter.requests, meter.inputs, meter.pending), (4, 400, 0))

    def test_parallel_quotas_bound_greedy_subtrees(self):
        def greedy(goal, role, capacity, reports):
            if capacity:
                return request(*[("Specialist", goal + str(i)) for i in range(capacity)])
            return solve("done")

        for budget in range(1, 65):
            limits = Limits(max_agents=20, max_depth=8, max_calls=budget)
            result = delegate("Goal", greedy, limits, workers=3)
            self.assertLessEqual(result["calls"], budget)
            self.assertLessEqual(result["agents"], limits.max_agents)
            self.assertLessEqual(result["peak_active"], 3)

    def test_serial_and_parallel_portfolio(self):
        serial = delegate(DEFAULT_GOAL, offline)
        self.assertEqual(serial["peak_active"], 1)
        for workers in (2, 4, 8):
            result = delegate(DEFAULT_GOAL, offline, workers=workers)
            self.assertEqual(result["tree"]["answer"], serial["tree"]["answer"])
            self.assertEqual(result["calls"], serial["calls"])

    def test_cli_and_limits(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["--workers", "2", "--json"]), 0)
        self.assertEqual(json.loads(output.getvalue())["workers"], 2)
        with redirect_stderr(StringIO()):
            for args in (["--workers", "0"], ["--workers", "9"], ["--delay-ms", "-1"],
                         ["--provider", "openai", "--delay-ms", "1"]):
                self.assertEqual(main(args), 2)

    def test_concurrent_reservations_share_one_limit(self):
        with TemporaryDirectory() as temp:
            meter = Meter(Path(temp) / "usage.sqlite3", Budget(requests=3))
            gate = Barrier(8, timeout=3)

            def worker(i):
                gate.wait()
                try:
                    ticket = meter.reserve("delegate")
                except ModelError as exc:
                    self.assertIn("request limit", str(exc))
                    return 0
                meter.settle(ticket, Usage(100, 10))
                return 1

            with ThreadPoolExecutor(max_workers=8) as pool:
                self.assertEqual(sum(pool.map(worker, range(8))), 3)
            self.assertEqual((meter.requests, meter.inputs, meter.outputs, meter.pending),
                             (3, 300, 30, 0))
