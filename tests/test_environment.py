"""Local change detection, checkpoint boundaries and fresh verification."""
from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app import environment, recovery
from app.plan import main
from app.task_plan import offline, validate


GOAL = "Plan introduction and contact"


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / "test.db"
        self.manifest = self.root / "requirements.txt"
        self.plan = validate(offline(GOAL, 4), 4)

    def trial(self, choose=recovery.offline, *, profile="lab", passed=True, **kwargs):
        def execute(row, strategy, workers):
            failed = strategy == "initial" or not passed
            return dict(exit_code=3 if failed else 0, failures=["outage"] if failed else [], output="")

        return recovery.recover(self.plan, choose, database=self.db, manifest_root=self.root,
                                execute=execute, learn=profile, adaptive=True, **kwargs)

    def teach(self):
        for _ in range(3):
            self.trial()

    def test_dependency_change_and_return_preserve_independent_history(self):
        self.teach()
        self.manifest.write_text("demo==2")
        planner = Mock(side_effect=recovery.offline)
        report = self.trial(planner, passed=False)
        self.assertEqual(report["environment"], dict(changed=["dependencies"], first=False, known=False))
        self.assertEqual(report["status"], "stopped")
        planner.assert_called_once()
        self.assertNotIn("environment", planner.call_args.args[1])
        self.manifest.unlink()
        report = self.trial(planner)
        self.assertTrue(report["environment"]["known"])
        self.assertTrue(report["decisions"][0]["learning"]["reused"])
        self.assertEqual([a["exit_code"] for a in report["attempts"]], [3, 0])
        self.assertEqual(planner.call_count, 1)

    def test_runtime_and_code_changes_are_detected(self):
        with patch.object(environment, "ROOT", self.root):
            app = self.root / "app"
            app.mkdir()
            source = app / "worker.py"
            source.write_text("value = 1")
            self.teach()
            source.write_text("value = 2")
            self.assertEqual(self.trial()["environment"]["changed"], ["code"])
            with patch.object(environment.platform, "python_version", return_value="new-version"):
                report = self.trial()
            self.assertEqual(report["environment"]["changed"], ["runtime"])
            self.assertFalse(report["environment"]["known"])

    def test_untracked_files_and_profile_isolation(self):
        self.teach()
        (self.root / ".env.local").write_text("ignored")
        (self.root / "README.md").write_text("documentation")
        env = self.trial()["environment"]
        self.assertEqual(env["changed"], [])
        self.assertTrue(env["known"])
        fresh = self.trial(profile="other")
        self.assertTrue(fresh["environment"]["first"])
        self.assertFalse(fresh["environment"]["known"])

    def test_manifest_contents_stay_local_and_edits_use_bytes(self):
        self.manifest.write_text("private-package==1")
        self.teach()
        self.manifest.write_text("private-package==2")
        report = self.trial()
        self.assertEqual(report["environment"]["changed"], ["dependencies"])
        with closing(sqlite3.connect(self.db)) as db:
            dump = " ".join(db.iterdump())
        for secret in ("private-package", str(self.root)):
            self.assertNotIn(secret, dump)
            self.assertNotIn(secret, json.dumps(report))

    def test_checkpoint_does_not_reuse_stale_success_or_change_profile(self):
        self.trial(checkpoint="saved")
        self.assertEqual(self.trial(checkpoint="saved")["resumed"], ["t1"])
        with self.assertRaisesRegex(ValueError, "different plan"):
            self.trial(checkpoint="saved", profile="other")
        self.manifest.write_text("changed")
        with self.assertRaisesRegex(ValueError, "different plan"):
            self.trial(checkpoint="saved")
        self.assertEqual(self.trial(checkpoint="new")["resumed"], [])

    def test_unknown_environment_cannot_increase_budget(self):
        self.teach()
        report = self.trial(workers=3, budget=0)
        self.assertEqual(report["environment"]["changed"], ["workers"])
        self.assertEqual(report["decisions"], [])
        self.assertEqual(report["status"], "stopped")

    def test_cli_worker_change_and_return_with_real_verification(self):
        args = ["Test API", "--run", "--replan", "offline", "--learn", "cli", "--environment"]
        with patch.object(recovery, "DATABASE", self.db):
            for workers, message in [(2, "first run"), (2, "unchanged"), (2, "unchanged"),
                                     (3, "workers | no matching history"),
                                     (2, "workers | matching history available")]:
                with redirect_stdout(StringIO()) as out:
                    self.assertEqual(main([*args, "--workers", str(workers)]), 0)
                self.assertIn("Environment: " + message, out.getvalue())
                self.assertIn("t1 | repair | passed", out.getvalue())
            self.assertIn("Trust: reuse", out.getvalue())
        with redirect_stderr(StringIO()):
            self.assertEqual(main([GOAL, "--run", "--replan", "offline", "--environment"]), 2)
            with self.assertRaises(SystemExit):
                main([*args, "--confidence"])
