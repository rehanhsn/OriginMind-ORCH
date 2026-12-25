import unittest

from app.agent import Agent
from app.demo import GOAL, make_team, verify
from app.orchestrator import run


class AgentTests(unittest.TestCase):
    def test_each_instance_has_its_own_counter(self):
        writer, reviewer = make_team()
        self.assertEqual(writer.run(GOAL, "", ()), "Press J.")
        self.assertEqual((writer.calls, reviewer.calls), (1, 0))

    def test_blank_role(self):
        with self.assertRaises(ValueError):
            Agent(" ", str)

    def test_invalid_action(self):
        with self.assertRaises(TypeError):
            Agent("Writer", "write")

    def test_blank_goal_does_not_count(self):
        writer, _ = make_team()
        with self.assertRaises(ValueError):
            writer.run(" ", "", ())
        self.assertEqual(writer.calls, 0)

    def test_review_loop(self):
        writer, reviewer = make_team()
        history = run(GOAL, writer.run, reviewer.run, verify)
        self.assertEqual([a.accepted for a in history], [False, True])
        self.assertEqual((writer.calls, reviewer.calls), (2, 2))

    def test_replace_writer_without_changing_the_loop(self):
        def write_hint(goal, previous, feedback):
            return "Press J to jump."

        writer = Agent("Concise writer", write_hint)
        _, reviewer = make_team()
        history = run(GOAL, writer.run, reviewer.run, verify)
        self.assertTrue(history[0].accepted)
        self.assertEqual((writer.calls, reviewer.calls), (1, 1))
