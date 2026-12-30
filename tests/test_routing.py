"""Selection, execution parity, budget boundaries and project-aware routing."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app.benchmark import run_case
from app.benchmark_cases import CASES
from app.route import main
from app.routing import CEILING, PROFILE, category, hint_plan, run_hint, workflow
from app.routing_eval import TEST, TRAIN, evaluate, fit
from app.team import Task
from app.workspace import Workspace


class HintTests(unittest.TestCase):
    def test_profile_reproducible_and_split_by_key(self):
        self.assertFalse({c.task.key for c in TRAIN} & {c.task.key for c in TEST})
        self.assertEqual(len(TRAIN) + len(TEST), len(CASES))
        self.assertEqual(fit(TRAIN), json.loads(PROFILE.read_text()))

    def test_individual_strategies_match_benchmark(self):
        for case in CASES:
            for baseline in run_case(case):
                with self.subTest(case=case.name, strategy=baseline.strategy):
                    result = run_hint(case.task, case.draft, baseline.strategy)
                    self.assertEqual(result["answer"], baseline.final)
                    self.assertEqual(result["feedback"], baseline.feedback)
                    self.assertEqual(result["delivered"], baseline.delivered)
                    self.assertLessEqual(result["steps"], CEILING[baseline.strategy])

    def test_comparison(self):
        report = evaluate(TEST, fit(TRAIN))
        self.assertEqual(report["results"]["profile"], {"success": 24, "steps": 76})
        self.assertEqual(report["results"]["routed"], {"success": 24, "steps": 60})
        self.assertEqual(report["results"]["D"], {"success": 24, "steps": 112})
        self.assertEqual(set(report["choices"]), set(CEILING))

    def test_input_signals_and_budget(self):
        task = Task()
        for draft, expected in [("J: jump", "A"), ("Press J.", "B"),
                                ("Do not press J to jump.", "C"), ("Press J twice to jump.", "D")]:
            self.assertEqual(hint_plan(task, draft)["strategy"], expected)
        self.assertEqual(category(Task(key="P"), "Press Z to jump."), "literal gap")
        with self.assertRaisesRegex(ValueError, "Budget"):
            hint_plan(task, "Press J twice to jump.", max_steps=4)
        with self.assertRaises(ValueError):
            hint_plan(Task(max_chars=1), "J")

    def test_profile_changes_selection(self):
        profile = fit(TRAIN)
        profile["standard"]["wins"]["A"] = 0
        self.assertEqual(hint_plan(Task(), "J: jump", profile=profile)["strategy"], "B")


class RoutingTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "projects.sqlite3"
        db = patch("app.workspace.DATABASE", self.path)
        db.start()
        self.addCleanup(db.stop)

    def cli(self, *args, status=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            result = main(args)
        self.assertEqual(result, status, err.getvalue())
        return err.getvalue() if status == 2 else out.getvalue()

    def test_preview_has_no_side_effects(self):
        with patch("app.route.integrate.main") as run:
            plan = self.cli("Repair client extractor", "--project", "lab", "--plan")
            self.assertEqual(json.loads(plan)["strategy"], "code repair")
            self.assertFalse(self.path.exists())
            run.assert_not_called()

    def test_only_selected_arm_runs(self):
        with patch("app.routing.review_hint") as critic, patch("app.routing.verify_hint") as check:
            self.assertIn("Steps used: 1", self.cli("--draft", "J: jump"))
            critic.assert_not_called()
            check.assert_not_called()

    def test_team_capacity(self):
        goal = "Plan the introduction and contact"
        self.assertEqual(workflow("Plan the introduction")["strategy"], "solo")
        self.assertEqual(workflow(goal, max_calls=3)["strategy"], "solo")
        self.assertEqual(workflow(goal, workers=1)["strategy"], "sequential")
        self.assertEqual(workflow(goal, max_calls=4)["strategy"], "parallel")
        self.assertIn("Agents: 1", self.cli(goal, "--max-calls", "3"))

    def test_reuse_and_audience_change(self):
        args = ["Plan introduction and contact", "--project", "brief"]
        self.assertIn("Selected parallel", self.cli(*args, "--audience", "classmates"))
        self.assertIn("Selected reuse", self.cli(*args))
        self.assertEqual(len(Workspace("brief").history()), 1)
        self.assertIn("strongest relevant skill", self.cli(*args, "--audience", "recruiters"))
        self.assertEqual(len(Workspace("brief").history()), 2)
        self.cli("Test API", "--project", "brief", status=2)

    def test_saved_project_never_drops_execution(self):
        project = ["--project", "users"]
        self.assertIn("Contract: verified", self.cli("Verify API contract", *project))
        self.assertIn("Execution: passed", self.cli("Test API", *project))
        self.cli("Verify API contract", *project, "--static-only", status=2)
        self.assertEqual(len(Workspace("users").history()), 2)
        self.assertIn("Code: passed", self.cli("Repair client extractor", *project))
        plan = json.loads(self.cli("Verify API contract", *project, "--plan"))
        self.assertTrue(plan["replay"])
        self.assertIn("replay proposals: 0", self.cli("Verify API contract", *project))

    def test_unknown_or_incompatible_tasks_stop(self):
        for args in (["Publish a website"], ["Plan introduction and delete a project"],
                     ["Test API", "--static-only"], ["Test API", "--max-calls", "1"],
                     ["--draft", "J: jump", "--project", "lab"],
                     ["Plan introduction", "--spec", "examples/users.json"]):
            self.cli(*args, status=2)
        self.assertFalse(self.path.exists())

    def test_preserves_unresolved_result(self):
        spec = Path(__file__).resolve().parents[1] / "examples" / "ambiguous.json"
        self.assertIn("needs decision", self.cli("Check contract", "--spec", str(spec), status=1))
