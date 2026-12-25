import unittest
from app.demo import GOAL, worker, critic, verify
from app.orchestrator import run


def approve(goal, draft):
    return ()


class ReviewTests(unittest.TestCase):
    def test_feedback_reaches_worker(self):
        history = run(GOAL, worker, critic, verify)
        self.assertEqual(len(history), 2)
        self.assertFalse(history[0].accepted)
        self.assertTrue(history[1].accepted)

    def test_false_approval_is_blocked(self):
        result = run(GOAL, lambda *_: "Jump.", approve, verify, 0)
        self.assertFalse(result[0].accepted)
        self.assertIn("Include the J key.", result[0].failures)

    def test_stop_when_stuck(self):
        self.assertEqual(len(run(GOAL, lambda *_: "Press J.", critic, verify, 8)), 2)

    def test_limit(self):
        history = run(GOAL, lambda g, old, f: old + "x", critic, verify, 2)
        self.assertEqual(len(history), 3)
        self.assertFalse(history[-1].accepted)

    def test_first_draft_passes(self):
        self.assertEqual(len(run(GOAL, lambda *_: "J to jump.", critic, verify)), 1)

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            run(GOAL, worker, critic, verify, -1)
