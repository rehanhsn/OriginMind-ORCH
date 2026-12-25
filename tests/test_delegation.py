"""Offline tests, including simulated OpenAI responses with a temporary meter."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import Mock, patch

from app.delegate import DEFAULT_GOAL, OpenAIDelegate, main, offline
from app.delegation import Limits, delegate
from app.registry import Registry
from tests.test_models import LocalTest, response
from app.usage import ModelError


def solve(text):
    return {"answer": text, "children": []}


def request(*tasks):
    return {"answer": "", "children": [
        {"role": role, "objective": task} for role, task in tasks
    ]}


class DelegationTests(unittest.TestCase):
    def test_portfolio_tree(self):
        result = delegate(DEFAULT_GOAL, offline)
        self.assertEqual((result["agents"], result["calls"]), (5, 7))
        root = result["tree"]
        content, interface = root["children"]
        layout, reviewer = interface["children"]
        self.assertIsNone(root["parent_id"])
        self.assertEqual(len({n["id"] for n in (root, content, interface, layout, reviewer)}), 5)
        for parent in (root, interface):
            self.assertEqual(parent["calls"], 2)
            for child in parent["children"]:
                self.assertEqual(child["parent_id"], parent["id"])
                self.assertIn(child["answer"], parent["answer"])
        self.assertEqual(reviewer["role"], "Accessibility reviewer")
        self.assertIn("visible focus", root["answer"])

    def test_same_provider_can_work_solo_or_choose_different_specialists(self):
        solo = delegate("Plan the introduction", offline)
        self.assertEqual((solo["agents"], solo["calls"]), (1, 1))
        pair = delegate("Plan the introduction and contact", offline)
        self.assertEqual([n["role"] for n in pair["tree"]["children"]],
                         ["Copywriter", "Contact editor"])

    def test_each_limit_can_shrink_the_tree_without_dropping_topics(self):
        full = delegate(DEFAULT_GOAL, offline)["tree"]["answer"]
        for limits, calls in [(Limits(max_depth=0), 1), (Limits(max_children=1), 1),
                              (Limits(max_agents=2), 1), (Limits(max_calls=3), 1),
                              (Limits(max_depth=1), 4), (Limits(max_agents=4), 4),
                              (Limits(max_calls=6), 4), (Limits(max_calls=7), 7)]:
            with self.subTest(limits=limits):
                result = delegate(DEFAULT_GOAL, offline, limits)
                self.assertEqual(result["calls"], calls)
                self.assertEqual(result["tree"]["answer"], full)

    def test_reserve_for_unstarted_sibling_and_both_syntheses(self):
        decide = Mock(side_effect=[
            request(("A", "First"), ("B", "Second")), request(("C", "Narrower")),
            solve("C contribution"), solve("A combined"), solve("B contribution"), solve("Done"),
        ])
        result = delegate("Goal", decide, Limits(max_calls=6))
        self.assertEqual(result["calls"], 6)
        self.assertEqual([call.args[2] for call in decide.call_args_list], [3, 1, 0, 0, 0, 0])
        self.assertEqual(decide.call_args_list[4].args[3], ())
        reports = decide.call_args_list[-1].args[3]
        self.assertEqual([r["answer"] for r in reports], ["A combined", "B contribution"])

    def test_greedy_provider_never_exhausts_an_accepted_tree(self):
        def greedy(goal, role, capacity, reports):
            if capacity:
                return request(*[("Researcher", goal + str(i)) for i in range(capacity)])
            return solve("Done")

        for budget in range(1, 65):
            limits = Limits(max_agents=32, max_depth=8, max_calls=budget)
            result = delegate("Root", greedy, limits)
            self.assertLessEqual(result["calls"], budget)
            self.assertLessEqual(result["agents"], limits.max_agents)

    def test_invalid_batch_registers_only_root(self):
        for child in ({"role": "a", "objective": "FIRST   task"},
                      {"role": "b", "objective": " goal "},
                      {"role": "", "objective": "Second"},
                      {"role": "b", "objective": "Second", "tool": "run"},
                      {"role": "b", "objective": "Second", "parent_id": "spoof"}):
            with self.subTest(child=child):
                proposal = request(("Writer", "First task"))
                proposal["children"].append(child)
                registry = Registry()
                with patch("app.delegation.Registry", return_value=registry):
                    with self.assertRaises(ValueError):
                        delegate("Goal", Mock(return_value=proposal))
                self.assertEqual(len(registry), 1)

    def test_invalid_decisions_stop_before_children(self):
        for reply in [None, {}, solve(" "), solve("x" * 601), solve("x\ny"),
                      dict(solve("ok"), action="x"), dict(request(("A", "First")), answer="ok"),
                      {"children": {}, "answer": ""}, request(("A", "One"), ("B", "Two"))]:
            with self.subTest(reply=reply):
                decide = Mock(return_value=reply)
                with self.assertRaises(ValueError):
                    delegate("Goal", decide, Limits(max_children=1))
                self.assertEqual(decide.call_count, 1)

    def test_repeating_a_grandparent_goal_fails(self):
        decide = Mock(side_effect=[request(("A", "First")), request(("B", "ROOT"))])
        with self.assertRaisesRegex(ValueError, "Repeated"):
            delegate("Root", decide)

    def test_cannot_delegate_during_synthesis(self):
        decide = Mock(side_effect=[request(("A", "One")), solve("ok"), request(("B", "Two"))])
        with self.assertRaisesRegex(ValueError, "at most 0"):
            delegate("Goal", decide)

    def test_cannot_ignore_capacity_at_any_boundary(self):
        for limits in (Limits(max_calls=2), Limits(max_depth=0), Limits(max_agents=1),
                       Limits(max_children=0)):
            decide = Mock(return_value=request(("A", "First")))
            with self.assertRaisesRegex(ValueError, "at most 0"):
                delegate("Goal", decide, limits)
            self.assertEqual(decide.call_count, 1)

    def test_offline_cli(self):
        output = StringIO()
        with patch("app.delegate.load_key") as key, redirect_stdout(output):
            self.assertEqual(main(["--json"]), 0)
        key.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["calls"], 7)

    def test_bad_inputs_never_print_a_result(self):
        for args in (["--max-agents", "0"], ["--max-calls", "-1"], ["--max-depth", "9"],
                     ["--max-children", "4"], ["  "], ["unrelated task"]):
            output = StringIO()
            with redirect_stdout(output), redirect_stderr(StringIO()):
                self.assertEqual(main(args), 2)
            self.assertEqual(output.getvalue(), "")


class LiveContractTests(LocalTest):
    def run_live(self):
        client = OpenAIDelegate("test-only", meter=self.meter, send=self.send)
        self.stdout, self.stderr = StringIO(), StringIO()
        with patch("app.delegate.load_key", return_value="test-only"), \
                patch("app.delegate.OpenAIDelegate", return_value=client), \
                redirect_stdout(self.stdout), redirect_stderr(self.stderr):
            return main(["--provider", "openai", "--json", "Plan a concert"])

    def test_arbitrary_generated_role_and_structured_synthesis(self):
        self.send.side_effect = [
            response(request(("Acoustician", "Plan sound check"))),
            response(solve("Check the rear seats.")), response(solve("Combined plan.")),
        ]
        self.assertEqual(self.run_live(), 0)
        result = json.loads(self.stdout.getvalue())
        self.assertEqual(result["max_calls"], 6)
        self.assertEqual(result["tree"]["answer"], "Combined plan.")
        self.assertEqual(result["calls"], self.meter.requests)
        self.assertEqual(result["actual_usage"]["input_tokens"], 300)
        self.assertEqual(result["tree"]["children"][0]["capacity"], 2)
        self.assertIn("API requests: 3", self.stderr.getvalue())
        bodies = [json.loads(c.args[1]) for c in self.send.call_args_list]
        for body in bodies:
            self.assertFalse(body["store"])
            self.assertTrue(body["text"]["format"]["strict"])
        first, child, last = (json.loads(body["input"]) for body in bodies)
        self.assertEqual(child, {"role": "Acoustician", "objective": "Plan sound check",
                                 "reports": [], "capacity": 2})
        self.assertEqual(first["objective"], last["objective"])
        self.assertEqual(last["capacity"], 0)
        self.assertEqual(last["reports"][0]["answer"], "Check the rear seats.")

    def test_failed_child_stops_synthesis_and_reports_usage(self):
        self.send.side_effect = [response(request(("Lead", "Part"))), ModelError("Stopped")]
        self.assertEqual(self.run_live(), 3)
        self.assertEqual(self.stdout.getvalue(), "")
        self.assertIn("API requests: 2", self.stderr.getvalue())
        self.assertIn("Unconfirmed", self.stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
