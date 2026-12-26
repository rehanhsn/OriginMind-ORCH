"""Exercise the trust policy through the same recovery path as normal plans."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import recovery
from app.plan import main
from app.task_plan import offline, validate


SOURCE = "Plan introduction and contact"
RELATED = SOURCE + " and project cards"


class ConfidenceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        database = patch("app.recovery.DATABASE", Path(temp.name) / "test.db")
        database.start()
        self.addCleanup(database.stop)

    def trial(self, goal=SOURCE, passed=True, planner=recovery.offline, **options):
        plan = validate(offline(goal, 4), 4)

        def execute(row, strategy, workers):
            failed = strategy == "initial" or not passed
            return dict(exit_code=3 if failed else 0, failures=["outage"] if failed else [], output="")

        return recovery.recover(plan, planner, learn="lab", confidence=True, execute=execute, **options)

    def stats(self, *args, **kwargs):
        return self.trial(*args, **kwargs)["decisions"][0]["learning"]["candidates"]["t1"]

    def test_exact_passes_require_three_before_reuse_and_failure_removes_it(self):
        planner = Mock(side_effect=recovery.offline)
        for verdict in ("neutral", "neutral", "prefer", "reuse"):
            stats = self.stats(planner=planner, passed=verdict != "reuse")
            self.assertEqual(stats["trust"]["verdict"], verdict)
        self.assertEqual(planner.call_count, 3)
        for _ in range(5):
            stats = self.stats(planner=planner)
            self.assertEqual(stats["rank"], 0)
            self.assertEqual(stats["trust"]["verdict"], "neutral")
        self.assertEqual(planner.call_count, 8)
        self.assertEqual(self.stats()["trust"]["verdict"], "reuse")

    def test_failures_defer_but_do_not_prohibit_retry(self):
        self.trial(passed=False)
        self.trial(passed=False)
        report = self.trial()
        stats = report["decisions"][0]["learning"]["candidates"]["t1"]
        self.assertEqual(stats["trust"]["verdict"], "defer")
        self.assertLess(stats["rank"], 0)
        self.assertEqual(report["status"], "completed")

    def test_related_history_cannot_bypass_planner_or_expose_scores(self):
        for _ in range(3):
            self.trial()
        planner = Mock(return_value=dict(strategy="stop", reason="Review needed"))
        report = self.trial(RELATED, planner=planner)
        decision = report["decisions"][0]
        self.assertEqual(report["status"], "stopped")
        self.assertEqual(len(report["attempts"]), 1)
        stats = decision["learning"]["candidates"]["t1"]
        self.assertEqual(stats["trust"]["verdict"], "prefer")
        self.assertAlmostEqual(stats["rank"], 1/3)
        planner.assert_called_once()
        self.assertNotIn("trust", planner.call_args.args[1])
        self.assertNotIn("related", planner.call_args.args[1])

    def test_low_overlap_and_direct_counterexample(self):
        for _ in range(3):
            self.trial()
        # Stop so the four-topic case cannot supply a new source for the next trial.
        stop = Mock(return_value=dict(strategy="stop", reason="Check"))
        weak = self.stats(RELATED + " and keyboard navigation", planner=stop)
        self.assertEqual(weak["related"]["similarity"], 0.5)
        self.assertEqual(weak["rank"], 0)
        self.trial(RELATED, passed=False)
        direct = self.stats(RELATED)
        self.assertNotIn("related", direct)
        self.assertEqual(direct["trust"]["verdict"], "neutral")

    def test_trust_never_increases_budget_or_unlocks_failed_prerequisite(self):
        for _ in range(3):
            self.trial()
        report = self.trial(budget=0, checkpoint="saved")
        self.assertFalse(report["decisions"])
        report = self.trial(checkpoint="saved")
        self.assertTrue(report["decisions"][0]["learning"]["reused"])
        report = self.trial(SOURCE + " then Test API", passed=False)
        self.assertEqual(report["blocked"], ["t2"])
        self.assertEqual(len(report["attempts"]), 2)

    def test_cli_offline_verifies_real_api_repair_after_reuse(self):
        args = ["Test API", "--run", "--learn", "cli", "--confidence", "--replan"]
        with patch("app.plan.load_key", side_effect=AssertionError):
            for verdict in ("neutral", "neutral", "prefer", "reuse"):
                with redirect_stdout(StringIO()) as out:
                    mode = "openai" if verdict == "reuse" else "offline"
                    self.assertEqual(main([*args, mode]), 0)
                self.assertIn("Trust: " + verdict, out.getvalue())
                self.assertIn("t1 | repair | passed", out.getvalue())

    def test_cli_requires_profile_and_one_policy(self):
        with redirect_stderr(StringIO()):
            self.assertEqual(main([SOURCE, "--run", "--replan", "offline", "--confidence"]), 2)
            with self.assertRaises(SystemExit) as exc:
                main([SOURCE, "--transfer", "--confidence"])
            self.assertEqual(exc.exception.code, 2)
