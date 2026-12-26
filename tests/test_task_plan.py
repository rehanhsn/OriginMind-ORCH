"""Plan validation and simulated OpenAI responses. No network credentials."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from unittest.mock import patch

from app.plan import main
from app.task_plan import Planner, offline, validate
from app.usage import ModelError
from tests.test_models import LocalTest, response


BRIEF = "Plan introduction and contact alongside verify API contract then test API"


class PlanTests(LocalTest):
    def cli(self, *args, status=0):
        out, err = StringIO(), StringIO()
        client = Planner("test-only", meter=self.meter, send=self.send)
        with patch("app.plan.load_key", return_value="test-only") as load, \
                patch("app.plan.Planner", return_value=client), \
                redirect_stdout(out), redirect_stderr(err):
            code = main([*args, "--json"])
        self.assertEqual(code, status, err.getvalue())
        if "openai" not in args:
            load.assert_not_called()
        if status >= 2:
            self.assertEqual(out.getvalue(), "")
            return err.getvalue()
        return json.loads(out.getvalue())

    def test_default_preview_routes_without_execution(self):
        with patch("app.plan.route.main") as run:
            result = self.cli(BRIEF)
            run.assert_not_called()
        self.assertEqual(result["stages"], [["t1", "t2"], ["t3"]])
        self.assertEqual([s["route"]["strategy"] for s in result["steps"]],
                         ["parallel", "contract", "execution"])

    def test_model_can_return_a_different_graph_out_of_order(self):
        proposal = offline(BRIEF, 4)
        proposal["steps"][0]["role"] = "Portfolio editor"
        proposal["steps"][2]["depends_on"] = ["t2"]
        proposal["steps"].reverse()
        self.send.return_value = response(proposal)
        request = "Check the API before testing it. Also prepare a short portfolio brief."
        result = self.cli(request, "--provider", "openai", "--max-steps", "3")
        body = json.loads(self.send.call_args.args[1])
        self.assertEqual(json.loads(body["input"]), {"request": request, "max_steps": 3})
        self.assertTrue(body["text"]["format"]["strict"])
        self.assertFalse(body["store"])
        self.assertEqual(self.meter.requests, 1)
        self.assertEqual(result["stages"], [["t2", "t1"], ["t3"]])
        self.assertEqual(result["steps"][1]["role"], "Portfolio editor")

    def test_unknown_offline_goal_needs_clarification(self):
        result = self.cli("Do something interesting", "--run", status=1)
        self.assertTrue(result["question"])
        self.assertFalse(result["steps"])

    def test_invalid_graph_and_untrusted_fields(self):
        for changes in ({"depends_on": ["absent"]}, {"depends_on": ["t3"]},
                        {"depends_on": ["t2", "t2"]}, {"id": "t2"}, {"id": "--arg"},
                        {"check": ""}, {"action": "Test API"}, {"tool": "shell"},
                        {"action": "--provider openai"}):
            with self.subTest(changes=changes):
                proposal = offline(BRIEF, 4)
                proposal["steps"][0].update(changes)
                with self.assertRaises(ValueError):
                    validate(proposal, 4)

    def test_question_cannot_hide_work(self):
        with self.assertRaises(ValueError):
            validate(dict(offline(BRIEF, 4), question="Which one?"), 4)

    def test_late_invalid_action_blocks_whole_plan(self):
        proposal = offline(BRIEF, 4)
        proposal["steps"][-1]["action"] = "Publish the website"
        self.send.return_value = response(proposal)
        with patch("app.plan.route.main") as run:
            self.cli(BRIEF, "--provider", "openai", "--run", status=2)
            run.assert_not_called()

    def test_manual_or_constrained_steps_require_review(self):
        proposal = offline(BRIEF, 4)
        manual = deepcopy(proposal)
        manual["steps"][-1]["action"] = "manual"
        for item in (manual, dict(proposal, constraints=["One page only"])):
            self.send.return_value = response(item)
            with patch("app.plan.route.main") as run:
                plan = self.cli(BRIEF, "--provider", "openai", "--run", status=1)
                self.assertEqual(plan["status"], "review required")
                run.assert_not_called()

    def test_boundaries_checked_before_running(self):
        with patch("app.plan.route.main") as run:
            self.cli(BRIEF, "--run", "--static-only", status=2)
            self.cli(BRIEF, "--run", "--max-steps", "2", status=2)
            self.cli(" ", "--provider", "openai", status=2)
            self.send.assert_not_called()
            run.assert_not_called()

    def test_failed_step_stops_following_work(self):
        with patch("app.plan.route.main", side_effect=[0, 1]) as run:
            plan = self.cli(BRIEF, "--run", status=1)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(plan["status"], "stopped")
            self.assertNotIn("t3", plan["results"])

    def test_real_local_workflows(self):
        result = self.cli(BRIEF, "--run")
        self.assertEqual(result["status"], "completed")
        self.assertIn("Execution: passed", result["results"]["t3"]["output"])

    def test_failed_provider_never_falls_back(self):
        self.send.side_effect = ModelError("OpenAI returned HTTP 401.")
        with patch("app.plan.route.main") as run:
            self.assertIn("401", self.cli(BRIEF, "--provider", "openai", "--run", status=3))
            self.assertEqual(self.meter.requests, 1)
            run.assert_not_called()
