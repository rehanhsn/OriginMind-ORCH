"""Recovery policy, retained progress and dependency enforcement."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app.plan import main
from app.recovery import Checkpoint, Replanner, offline, recover
from app.task_plan import offline as parse, validate
from app.usage import Meter, ModelError
from tests.test_models import response


GOAL = "Test API alongside Plan introduction then Verify API contract"


def outcome(code):
    return dict(exit_code=code, failures=["API collection key"] if code else [], output="private")


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        database = patch("app.recovery.DATABASE", self.root / "progress.sqlite3")
        database.start()
        self.addCleanup(database.stop)
        self.plan = validate(parse(GOAL, 4), 4)

    def cli(self, *args, code=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = main([GOAL, "--json", *args])
        self.assertEqual(status, code, err.getvalue())
        if code >= 2:
            return err.getvalue()
        return json.loads(out.getvalue())

    def test_real_failure_independent_work_resume_and_no_repeat(self):
        args = ["--run", "--checkpoint", "demo", "--replan", "offline"]
        stopped = self.cli(*args, "--max-replans", "0", code=1)["recovery"]
        self.assertEqual(stopped["blocked"], ["t3"])
        self.assertEqual(stopped["results"]["t2"]["exit_code"], 0)
        self.assertEqual(len(stopped["attempts"][0]["failures"]), 3)
        saved = self.cli(*args)["recovery"]
        self.assertEqual(saved["resumed"], ["t2"])
        self.assertEqual(saved["results"]["t2"], stopped["results"]["t2"])
        self.assertEqual([a["step"] for a in saved["attempts"]], ["t1", "t2", "t1", "t3"])
        self.assertEqual(saved["decisions"][0]["revised"][-1]["requires"], ["t1"])
        with patch("app.recovery.attempt") as run, patch("app.plan.load_key") as load:
            self.cli("--run", "--checkpoint", "demo", "--replan", "openai")
            run.assert_not_called()
            load.assert_not_called()

    def test_failed_repair_cannot_be_repeated_or_unlock_dependent(self):
        with patch("app.recovery.attempt", side_effect=[outcome(1), outcome(0), outcome(1)]):
            report = recover(self.plan, offline, budget=3)
        self.assertEqual(len(report["decisions"]), 1)
        self.assertEqual(report["status"], "stopped")
        self.assertEqual(report["blocked"], ["t3"])

    def test_branch_without_repair_does_not_starve_other_branches(self):
        with patch("app.recovery.attempt", side_effect=[outcome(2), outcome(3), outcome(0)]):
            report = recover(self.plan, offline)
        self.assertEqual(report["decisions"][0]["strategy"], "retry")
        self.assertEqual(report["decisions"][0]["step"], "t2")
        self.assertEqual(report["blocked"], ["t3"])

    def test_parallel_failure_can_switch_to_serial(self):
        plan = validate(parse("Plan introduction and contact", 4), 4)
        with patch("app.recovery.attempt", side_effect=[outcome(1), outcome(0)]) as call:
            report = recover(plan, offline)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(call.call_args.args[1], "serial")

    def test_untrusted_repair_is_rejected(self):
        for reply in (dict(strategy="skip", reason="done"),
                      dict(strategy="repair", reason="ok", command="extra"),
                      dict(strategy="serial", reason="not available")):
            with patch("app.recovery.attempt", side_effect=[outcome(1), outcome(0)]) as call:
                with self.assertRaisesRegex(ValueError, "Invalid recovery"):
                    recover(self.plan, Mock(return_value=reply))
                self.assertEqual(call.call_count, 2)

    def test_stop_and_budget_survive_resume(self):
        stop = Mock(return_value=dict(strategy="stop", reason="Need help"))
        with patch("app.recovery.attempt", side_effect=[outcome(1), outcome(3)]):
            recover(self.plan, stop, checkpoint="saved")
            report = recover(self.plan, stop, checkpoint="saved", budget=3)
        self.assertEqual(stop.call_count, 1)
        self.assertEqual(report["status"], "stopped")

    def test_checkpoint_identity_and_concurrency(self):
        first = Checkpoint("lab", self.plan)
        stale = Checkpoint("lab", self.plan)
        first.save({})
        with self.assertRaisesRegex(ValueError, "changed"):
            stale.save({})
        with self.assertRaisesRegex(ValueError, "different"):
            Checkpoint("lab", dict(self.plan, objective="changed"))
        with self.assertRaises(ValueError):
            Checkpoint("../lab", self.plan)

    def test_live_adapter_only_receives_summary(self):
        send = Mock(return_value=response(dict(strategy="repair", reason="Recheck the response")))
        client = Replanner("test-only", meter=Meter(self.root / "meter.sqlite3"), send=send)
        with patch("app.recovery.attempt", side_effect=[outcome(1), outcome(0), outcome(0), outcome(0)]):
            result = recover(self.plan, client.choose)
        data = json.loads(json.loads(send.call_args.args[1])["input"])
        self.assertEqual(data["available"], ["repair", "stop"])
        self.assertEqual(data["completed"], ["t2"])
        self.assertNotIn("private", json.dumps(data))
        self.assertNotIn(GOAL, json.dumps(data))
        self.assertEqual(result["status"], "completed")
        self.assertEqual(client.meter.requests, 1)

    def test_provider_error_leaves_reusable_checkpoint(self):
        with patch("app.recovery.attempt", side_effect=[outcome(1), outcome(0), outcome(0), outcome(0)]):
            with self.assertRaises(ModelError):
                recover(self.plan, Mock(side_effect=ModelError("Unavailable")), checkpoint="demo")
            saved = recover(self.plan, offline, checkpoint="demo")
        self.assertEqual(saved["resumed"], ["t2"])

    def test_invalid_options_and_static_only(self):
        with patch("app.recovery.attempt") as run:
            self.cli("--replan", "offline", code=2)
            self.cli("--run", "--checkpoint", "demo", code=2)
            self.cli("--run", "--static-only", "--replan", "offline", code=2)
            run.assert_not_called()
