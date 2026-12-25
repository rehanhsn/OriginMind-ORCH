import unittest

from app.agent import Agent, State
from app.registry import AgentFactory, Registry
from app.team import Task, execute


class LifecycleTests(unittest.TestCase):
    def test_state_and_retry(self):
        def action(goal):
            self.assertIs(agent.state, State.RUNNING)
            if agent.calls == 1:
                raise RuntimeError("offline")
            return goal

        agent = Agent("Writer", action)
        self.assertIs(agent.state, State.READY)
        with self.assertRaisesRegex(RuntimeError, "offline"):
            agent.run("try")
        self.assertIs(agent.state, State.FAILED)
        self.assertEqual(agent.run("retry"), "retry")
        self.assertIs(agent.state, State.COMPLETED)
        self.assertEqual(agent.calls, 2)

    def test_no_reentry(self):
        agent = Agent("Loop", lambda goal: agent.run(goal))
        with self.assertRaisesRegex(RuntimeError, "already running"):
            agent.run("start")
        self.assertEqual(agent.calls, 1)

    def test_identity(self):
        a, b = Agent("A", str), Agent("A", str)
        self.assertNotEqual(a.id, b.id)
        with self.assertRaises(AttributeError):
            a.parent_id = b.id


class RegistryTests(unittest.TestCase):
    def test_parent_lookup_and_duplicates(self):
        reg = Registry()
        root = reg.register(Agent("A", str))
        child = reg.register(Agent("B", str, parent_id=root.id))
        self.assertEqual(reg.children(root.id), (child,))
        self.assertIs(reg.get(child.id), child)
        with self.assertRaises(ValueError):
            reg.register(root)
        with self.assertRaises(KeyError):
            reg.register(Agent("C", str, parent_id="missing"))
        self.assertEqual(len(list(reg)), 2)

    def test_limits(self):
        for setting in ("max_agents", "max_depth", "max_children"):
            with self.subTest(limit=setting):
                reg = Registry(**{setting: 1 if setting == "max_agents" else 0})
                factory = AgentFactory(reg, {"A": str})
                root = factory.create("A")
                with self.assertRaises(ValueError):
                    factory.create("A", parent_id=root.id)
                self.assertFalse(reg.children(root.id))

    def test_role_allowlist(self):
        reg = Registry()
        with self.assertRaises(ValueError):
            AgentFactory(reg, {"Writer": str}).create("Unknown")
        self.assertFalse(list(reg))

    def test_bad_limits(self):
        for args in (dict(max_agents=0), dict(max_children=-1), dict(max_depth=True)):
            with self.assertRaises(ValueError):
                Registry(**args)


class TeamTests(unittest.TestCase):
    def test_team(self):
        history, reg = execute(Task())
        roles = {a.role: a for a in reg}
        self.assertEqual(len(roles), 5)
        self.assertEqual(roles["Critic"].parent_id, roles["Writer"].id)
        self.assertEqual(roles["Verifier"].parent_id, roles["Coordinator"].id)
        self.assertTrue(all(a.state is State.COMPLETED for a in reg))
        self.assertEqual([a.accepted for a in history], [False, True])

    def test_exact_limit(self):
        history, _ = execute(Task("Space", "move left", 16))
        self.assertEqual(history[-1].draft, "Space: move left")
        self.assertTrue(history[-1].accepted)

    def test_impossible_length(self):
        history, _ = execute(Task(max_chars=1))
        self.assertFalse(history[-1].accepted)
        self.assertTrue(history[-1].failures)

    def test_no_revisions(self):
        history, _ = execute(Task("jump", "jump", max_revisions=0))
        self.assertEqual(len(history), 1)
        self.assertFalse(history[0].accepted)

    def test_invalid_constraints(self):
        for args in (dict(key=""), dict(action=" "), dict(max_chars=0),
                     dict(max_revisions=6), dict(max_chars=True)):
            with self.assertRaises(ValueError):
                Task(**args)
