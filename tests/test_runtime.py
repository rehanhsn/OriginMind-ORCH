"""Attempt-level changes, failed predictions and bounded recovery."""
from contextlib import closing, redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import recovery
from app.plan import main
from app.task_plan import offline, validate


FIRST = "Plan introduction and contact"
SECOND = "Plan project cards and keyboard navigation"
PAIR = FIRST + " alongside " + SECOND


def result(code, symptom="outage"):
    return dict(exit_code=code, failures=[symptom] if code else [], output="local")


def retry_passes(row, strategy, workers):
    return result(3 if strategy == "initial" else 0)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "test.db"
        self.manifest = self.root / "requirements.txt"

    def trial(self, goal=FIRST, execute=retry_passes, choose=recovery.offline, **options):
        return recovery.recover(validate(offline(goal, 4), 4), choose, execute=execute,
                                learn="lab", database=self.db, manifest_root=self.root,
                                monitor=True, **options)

    def teach(self, goal=FIRST):
        for _ in range(3):
            self.trial(goal)

    def test_failed_prediction_replans_after_resume_and_preserves_budget(self):
        self.teach()
        self.teach(SECOND)
        stopped = self.trial(PAIR, lambda *args: result(3), checkpoint="demo")
        self.assertTrue(stopped["decisions"][0]["learning"]["reused"])
        sample = stopped["attempts"][-1]["runtime"]
        self.assertEqual((sample["expected"], sample["actual"]), ("pass", "fail"))
        self.assertEqual(sample["diagnosis"], "Original failure persisted.")
        self.assertEqual(len(stopped["decisions"]), 1)
        planner = Mock(side_effect=recovery.offline)
        saved = self.trial(PAIR, choose=planner, budget=2, checkpoint="demo")
        planner.assert_called_once()
        self.assertEqual(planner.call_args.args[1]["remaining"], 1)
        self.assertNotIn("runtime", planner.call_args.args[1])
        stats = saved["decisions"][-1]["learning"]["candidates"]["t2"]
        self.assertEqual(stats["prior_trust"]["verdict"], "reuse")
        self.assertEqual(stats["trust"]["verdict"], "neutral")
        self.assertEqual(len(saved["attempts"]), 4)
        self.assertEqual(saved["status"], "stopped")
        self.assertTrue(self.trial(SECOND)["decisions"][0]["learning"]["reused"])

    def test_different_symptoms_keep_independent_trust(self):
        self.teach()

        def distinct(row, strategy, workers):
            return result(3, "different") if strategy == "initial" else result(0)

        for _ in range(3):
            self.trial(SECOND, distinct)

        def execute(row, strategy, workers):
            if row["id"] == "t2":
                return distinct(row, strategy, workers)
            return result(3 if strategy == "initial" else 2)

        report = self.trial(PAIR, execute, budget=2)
        self.assertEqual(report["attempts"][2]["runtime"]["diagnosis"], "Failure symptoms changed.")
        self.assertTrue(report["decisions"][-1]["learning"]["reused"])

    def test_mixed_environment_retry_is_not_learned_and_checkpoint_moves(self):
        def switch(row, strategy, workers):
            if strategy == "retry":
                self.manifest.write_text("demo==2")
            return retry_passes(row, strategy, workers)

        report = self.trial(execute=switch, checkpoint="saved")
        sample = report["attempts"][-1]["runtime"]
        self.assertTrue(sample["withheld"])
        self.assertEqual(sample["changed"], ["dependencies"])
        self.assertEqual(self.trial(checkpoint="saved")["resumed"], ["t1"])
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM lessons").fetchone()[0], 0)
        self.manifest.unlink()
        with self.assertRaisesRegex(ValueError, "different plan"):
            self.trial(checkpoint="saved")

    def test_change_does_not_repeat_completed_work_or_unlock_blocked_tasks(self):
        def execute(row, strategy, workers):
            if row["id"] == "t1":
                return result(0)
            self.manifest.write_text("demo==2")
            return result(3)

        report = self.trial(PAIR + " then Test API", execute, budget=0)
        self.assertEqual([a["step"] for a in report["attempts"]], ["t1", "t2"])
        self.assertEqual(report["blocked"], ["t3"])
        self.assertEqual(report["decisions"], [])

    def test_unexpected_success_is_also_visible(self):
        for _ in range(2):
            self.trial(execute=lambda *args: result(3))
        report = self.trial()
        sample = report["attempts"][-1]["runtime"]
        self.assertTrue(sample["unexpected"])
        self.assertEqual((sample["expected"], sample["actual"]), ("fail", "pass"))
        self.assertEqual(report["status"], "completed")

    def test_cli_reports_timing_and_keeps_monitor_optional(self):
        args = ["Test API", "--run", "--replan", "offline"]
        with patch.object(recovery, "DATABASE", self.db), redirect_stdout(StringIO()) as out:
            self.assertEqual(main([*args, "--learn", "demo", "--monitor"]), 0)
            self.assertIn("ms | expected unknown | observed pass", out.getvalue())
        with redirect_stderr(StringIO()):
            self.assertEqual(main([*args, "--monitor"]), 2)
            with self.assertRaises(SystemExit):
                main([*args, "--learn", "demo", "--monitor", "--environment"])
