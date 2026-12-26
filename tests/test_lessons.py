"""Cross-run learning uses actual outcomes and leaves verification in control."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app.plan import main
from app.recovery import offline, recover
from app.task_plan import offline as parse, validate


def plan(goal):
    return validate(parse(goal, 4), 4)


def result(code, check="order"):
    return dict(exit_code=code, failures=[check] if code else [], output="private output")


class LessonTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "progress.db"
        database = patch("app.recovery.DATABASE", self.path)
        database.start()
        self.addCleanup(database.stop)
        self.api = plan("Test API")

    def trial(self, code=0, check="order", profile="lab", choose=offline, **kwargs):
        with patch("app.recovery.attempt", side_effect=[result(1, check), result(code)]):
            report = recover(self.api, choose, learn=profile, **kwargs)
        return report["decisions"][0]["learning"]

    def test_real_runs_learn_and_retest_without_loading_a_key(self):
        args = ["Test API", "--run", "--learn", "lab", "--json", "--replan"]
        with patch("app.plan.load_key", side_effect=AssertionError):
            for i, mode in enumerate(["offline", "offline", "openai"]):
                with redirect_stdout(StringIO()) as out:
                    self.assertEqual(main([*args, mode]), 0)
                report = json.loads(out.getvalue())["recovery"]
                lesson = report["decisions"][0]["learning"]
                self.assertEqual(lesson["candidates"]["t1"]["trials"], i)
                self.assertEqual(lesson["reused"], i == 2)
                self.assertEqual([a["exit_code"] for a in report["attempts"]], [1, 0])

    def test_failure_removes_trust_then_ages_out(self):
        self.trial()
        self.trial()
        self.assertTrue(self.trial(1)["reused"])
        choose = Mock(side_effect=offline)
        for _ in range(5):
            self.assertFalse(self.trial(choose=choose)["reused"])
        self.assertEqual(choose.call_count, 5)
        recovered = self.trial()
        self.assertEqual(recovered["candidates"]["t1"]["trials"], 5)
        self.assertTrue(recovered["reused"])

    def test_failed_repair_yields_budget_to_another_task(self):
        both = plan("Test API alongside Plan introduction and contact")
        self.trial(1)
        self.trial(1)
        with patch("app.recovery.attempt", side_effect=[result(1), result(1), result(0)]):
            report = recover(both, offline, learn="lab")
        self.assertEqual(report["status"], "stopped")
        self.assertEqual(len(report["decisions"]), 1)
        decision = report["decisions"][0]
        self.assertEqual((decision["step"], decision["strategy"]), ("t2", "serial"))
        self.assertEqual(decision["learning"]["candidates"]["t1"]["rank"], -1)

    def test_success_moves_later_step_first_without_bypassing_budget(self):
        both = plan("Plan introduction and contact alongside Test API")
        self.trial()
        self.trial()
        with patch("app.recovery.attempt", side_effect=[result(1), result(1), result(0)]):
            report = recover(both, Mock(side_effect=AssertionError), learn="lab")
        self.assertEqual([d["step"] for d in report["decisions"]], ["t2"])
        with patch("app.recovery.attempt", return_value=result(1)):
            self.assertEqual(recover(self.api, offline, budget=0, learn="lab")["decisions"], [])

    def test_history_is_scoped_and_does_not_store_outputs(self):
        self.trial()
        self.trial()
        for lesson in [self.trial(profile="other"), self.trial(check="other check"),
                       self.trial(workers=3)]:
            self.assertEqual(lesson["candidates"]["t1"]["trials"], 0)
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        dump = " ".join(db.iterdump())
        for private in ("Test API", "private output", "other check"):
            self.assertNotIn(private, dump)

    def test_checkpoint_replay_does_not_count_twice(self):
        self.trial(checkpoint="demo")
        with patch("app.recovery.attempt", side_effect=AssertionError):
            recover(self.api, offline, learn="lab", checkpoint="demo")
        self.assertEqual(self.trial()["candidates"]["t1"]["trials"], 1)

    def test_disabled_by_default_and_invalid_options(self):
        with patch("app.recovery.attempt", side_effect=[result(1), result(0)]):
            report = recover(self.api, offline)
        self.assertNotIn("learning", report["decisions"][0])
        self.assertFalse(self.path.exists())
        with redirect_stderr(StringIO()):
            self.assertEqual(main(["Test API", "--learn", "lab"]), 2)
            self.assertEqual(main(["Test API", "--run", "--replan", "offline",
                                   "--learn", "../bad"]), 2)
