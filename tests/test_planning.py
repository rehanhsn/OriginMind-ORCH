from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from app.agent import Agent
from app.planning import Limits, offline_planner, validate_plan
from app.registry import Registry
from app.team import Task, execute, main


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def example(name):
    path = EXAMPLES / name
    return json.loads(path.read_text(encoding="utf-8"))


class PlanTests(unittest.TestCase):
    def validate(self, proposal, **limits):
        return validate_plan(proposal, max_revisions=2, limits=Limits(**limits))

    def test_default_plan_and_exact_budget(self):
        proposal = offline_planner("goal", 2)
        plan = self.validate(proposal, max_calls=11, max_depth=1)
        self.assertEqual(plan.required_calls, 11)
        self.assertEqual([s.id for s in plan.steps], ["draft", "review", "check"])
        proposal["steps"][1]["depends_on"].clear()
        self.assertEqual(plan.steps[1].depends_on, ("draft",))

    def test_unknown_and_duplicate_roles_or_ids(self):
        for field, value, error in [
            ("role", "Coordinator", "Unknown role"),
            ("role", "Planner", "Unknown role"),
            ("role", "Writer", "Duplicate role"),
            ("id", "draft", "Duplicate step"),
            ("id", " ", "step ID"),
        ]:
            with self.subTest(field=field, value=value):
                proposal = offline_planner("goal", 1)
                proposal["steps"][2][field] = value
                with self.assertRaisesRegex(ValueError, error):
                    self.validate(proposal)

    def test_required_roles_and_exact_fields(self):
        rows = offline_planner("goal", 1)["steps"]
        for bad in [None, [], {}, {"steps": rows}, {"steps": rows[:2], "max_revisions": 1},
                    {"steps": rows, "max_revisions": 1, "max_calls": 1000},
                    {"steps": [*rows[:2], dict(rows[2], action="override")], "max_revisions": 1}]:
            with self.subTest(proposal=bad), self.assertRaises(ValueError):
                self.validate(bad)

    def test_bad_dependencies(self):
        for deps, error in [
            ("draft", "distinct"), ([[]], "distinct"), (["draft", "draft"], "distinct"),
            (["missing"], "Unknown dependency"), (["review"], "cycle"),
            ([], "directly"), (["check"], "directly"),
        ]:
            with self.subTest(deps=deps):
                proposal = offline_planner("goal", 1)
                proposal["steps"][1]["depends_on"] = deps
                with self.assertRaisesRegex(ValueError, error):
                    self.validate(proposal)

    def test_dependency_depth_counts_edges(self):
        proposal = example("verify-first.json")
        with self.assertRaisesRegex(ValueError, "exceeds plan depth"):
            self.validate(proposal, max_depth=1)
        plan = self.validate(proposal, max_depth=2)
        self.assertEqual([s.id for s in plan.steps], ["draft", "check", "review"])

    def test_every_three_step_graph(self):
        # Each of three steps can name any subset of three IDs, even itself.
        ids = ("draft", "review", "check")
        subsets = [tuple(x for x, use in zip(ids, mask) if use)
                   for mask in product((False, True), repeat=3)]
        valid = {
            ((), ("draft",), ("draft",)),
            ((), ("draft", "check"), ("draft",)),
            ((), ("draft",), ("draft", "review")),
        }
        for graph in product(subsets, repeat=3):
            proposal = offline_planner("goal", 1)
            for row, deps in zip(proposal["steps"], graph):
                row["depends_on"] = list(deps)
            with self.subTest(graph=graph):
                if graph not in valid:
                    with self.assertRaises(ValueError):
                        self.validate(proposal)
                    continue
                finished = set()
                for step in self.validate(proposal).steps:
                    self.assertTrue(finished.issuperset(step.depends_on))
                    finished.add(step.id)
                self.assertEqual(finished, set(ids))

    def test_revision_limits_cannot_be_raised_by_provider(self):
        for value in (-1, 3, True, 1.0, "1"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "revisions"):
                self.validate(offline_planner("goal", value))

    def test_invalid_limits(self):
        for args in ({"max_calls": 4}, {"max_calls": 5.0}, {"max_depth": -1},
                     {"max_depth": True}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                Limits(**args)


class ExecutionTests(unittest.TestCase):
    def test_budget_boundaries_for_every_allowed_revision_count(self):
        for revisions, cap, chars in product(range(6), range(5, 21), (1, 44)):
            with self.subTest(revisions=revisions, cap=cap, chars=chars):
                task = Task(max_revisions=revisions, max_chars=chars)
                limits = Limits(max_calls=cap)
                worst_case = 5 + 3 * revisions
                if worst_case > cap:
                    with self.assertRaisesRegex(ValueError, "budget"):
                        execute(task, limits=limits)
                    continue
                history, registry = execute(task, limits=limits)
                self.assertLessEqual(sum(a.calls for a in registry), worst_case)
                self.assertEqual(history[-1].accepted, chars == 44 and revisions > 0)

    def test_rejection_before_creating_workers(self):
        for proposal, error in [
            (example("cycle.json"), "cycle"),
            (offline_planner("goal", 2), "11 calls, budget is 10"),
        ]:
            with self.subTest(error=error):
                provider = Mock(return_value=proposal)
                registered = []
                register = Registry.register

                def record(registry, agent):
                    registered.append(agent.role)
                    return register(registry, agent)

                with patch.object(Registry, "register", record), self.assertRaisesRegex(ValueError, error):
                    execute(Task(), provider=provider, limits=Limits(max_calls=10))
                self.assertEqual(registered, ["Coordinator", "Planner"])
                provider.assert_called_once_with(Task().goal, 2)

    def test_actual_calls_follow_dependencies_and_isolate_reviews(self):
        provider = Mock(return_value=example("verify-first.json"))
        events = []
        run = Agent.run

        def record(agent, *args):
            events.append((agent.role, args))
            return run(agent, *args)

        with patch.object(Agent, "run", record):
            history, registry = execute(Task(), provider=provider, limits=Limits(max_calls=8))
        self.assertEqual([role for role, _ in events],
                         ["Coordinator", "Planner"] + ["Writer", "Verifier", "Critic"] * 2)
        self.assertEqual(events[3][1], (Task().goal, history[0].draft))
        self.assertEqual(events[4][1], events[3][1])
        self.assertEqual(events[5][1], (Task().goal, history[0].draft,
                                        history[0].criticism + history[0].failures))
        self.assertTrue(history[-1].accepted)
        self.assertEqual(sum(a.calls for a in registry), 8)

    def test_planner_can_request_fewer_rounds(self):
        provider = Mock(return_value=offline_planner("goal", 0))
        history, registry = execute(Task(), provider=provider, limits=Limits(max_calls=5))
        self.assertFalse(history[-1].accepted)
        self.assertEqual(len(history), 1)
        self.assertEqual(sum(a.calls for a in registry), 5)

    def test_early_success_and_stall_leave_unused_calls(self):
        for chars, expected, accepted in [(44, 8, True), (1, 11, False)]:
            with self.subTest(chars=chars):
                history, registry = execute(Task(max_chars=chars, max_revisions=5))
                self.assertEqual(history[-1].accepted, accepted)
                self.assertEqual(sum(a.calls for a in registry), expected)


class CommandTests(unittest.TestCase):
    def test_accepts_example_at_exact_budget(self):
        with redirect_stdout(StringIO()) as output:
            code = main(["--plan", str(EXAMPLES / "verify-first.json"), "--max-calls", "8"])
        self.assertEqual(code, 0)
        self.assertIn("Writer -> Verifier -> Critic", output.getvalue())
        self.assertIn("8/8", output.getvalue())

    def test_unresolved_is_distinct_from_invalid(self):
        with redirect_stdout(StringIO()) as output:
            code = main(["--max-calls", "5", "--max-revisions", "0"])
        self.assertEqual(code, 1)
        self.assertIn("UNRESOLVED", output.getvalue())

        with redirect_stdout(StringIO()) as output, redirect_stderr(StringIO()) as errors:
            with self.assertRaises(SystemExit) as error:
                main(["--plan", str(EXAMPLES / "cycle.json")])
        self.assertEqual(error.exception.code, 2)
        self.assertIn("Dependency cycle", errors.getvalue())
        self.assertNotIn("Execution order", output.getvalue())
