"""Related lessons guide priority without becoming direct experience."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app.plan import main
from app.recovery import offline, recover
from app.task_plan import offline as parse, validate
from examples.transfer import demo, OTHER, SOURCE, TARGET


def outcome(code, symptom="outage"):
    return dict(exit_code=code, failures=[symptom] if code else [], output="")


class TransferTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        database = patch("app.recovery.DATABASE", Path(temp.name) / "test.db")
        database.start()
        self.addCleanup(database.stop)

    def trial(self, goal, *, initial=3, symptom="outage", code=0, workers=2,
              choose=offline, profile="practice", transfer=True, **kwargs):
        plan = validate(parse(goal, 4), 4, workers=workers)
        results = [outcome(initial, symptom)] * len(plan["steps"]) + [outcome(code)]
        with patch("app.recovery.attempt", side_effect=results):
            report = recover(plan, choose, workers=workers, learn=profile,
                             transfer=transfer, **kwargs)
        return report["decisions"][0]

    def stats(self, goal, **kwargs):
        return self.trial(goal, **kwargs)["learning"]["candidates"]["t1"]

    def teach(self, **kwargs):
        for _ in range(2):
            self.trial(SOURCE, **kwargs)

    def test_reorders_but_still_asks_the_planner_and_keeps_history_local(self):
        self.teach()
        planner = Mock(side_effect=offline)
        decision = self.trial(f"{OTHER} alongside {TARGET}", choose=planner)
        self.assertEqual(decision["step"], "t2")
        self.assertFalse(decision["learning"]["reused"])
        stats = decision["learning"]["candidates"]["t2"]
        self.assertEqual(stats["trials"], 0)
        self.assertAlmostEqual(stats["rank"], 1/3)
        self.assertEqual(stats["related"]["shared"], ["contact", "introduction"])
        planner.assert_called_once()
        self.assertEqual(planner.call_args.args[1], decision["evidence"])
        self.assertNotIn("related", decision["evidence"])

    def test_failures_reduce_priority_and_one_outcome_is_neutral(self):
        self.trial(SOURCE, code=3)
        self.assertEqual(self.stats(TARGET, profile="isolated")["rank"], 0)
        one = self.stats(TARGET, checkpoint="once")
        self.assertEqual(one["related"]["trials"], 1)
        self.assertEqual(one["rank"], 0)
        self.teach(code=3, profile="negative")
        decision = self.trial(f"{TARGET} alongside {OTHER}", profile="negative")
        self.assertEqual(decision["step"], "t2")
        self.assertLess(decision["learning"]["candidates"]["t1"]["rank"], 0)

    def test_exact_evidence_overrides_transfer_even_after_one_failure(self):
        self.teach()
        self.assertIn("related", self.stats(TARGET, code=3))
        direct = self.stats(TARGET)
        self.assertEqual((direct["passed"], direct["trials"], direct["rank"]), (0, 1, 0))
        self.assertNotIn("related", direct)

    def test_isolation(self):
        self.teach()
        for goal, kwargs in [(TARGET, dict(transfer=False)), (TARGET, dict(workers=3)),
                             (TARGET, dict(symptom="storage")), (TARGET, dict(initial=1)),
                             (TARGET, dict(profile="other")), ("Test API", {}),
                             ("Plan contact and project cards", {}), (OTHER, {}),
                             ("Plan contact and introduction", {})]:
            with self.subTest(goal=goal, kwargs=kwargs):
                self.assertNotIn("related", self.stats(goal, **kwargs))

    def test_nearest_source_wins_over_more_recent_weaker_matches(self):
        larger = TARGET + " and keyboard navigation"
        for _ in range(2):
            self.trial(larger, code=3)
        self.teach()
        stats = self.stats(TARGET)
        self.assertEqual(stats["related"]["similarity"], 0.75)
        self.assertEqual(stats["related"]["passed"], 0)
        self.assertLess(stats["rank"], 0)

    def test_checkpoint_replay_does_not_create_a_second_observation(self):
        self.trial(SOURCE, code=3, checkpoint="saved")
        self.trial(SOURCE, code=3, checkpoint="saved")
        self.assertEqual(self.stats(TARGET + " and keyboard navigation")["related"]["trials"], 1)

    def test_recent_five_across_equal_matches(self):
        self.trial(SOURCE, code=3)
        for _ in range(5):
            self.trial("Plan contact and project cards")
        stats = self.stats(TARGET)["related"]
        self.assertEqual((stats["trials"], stats["passed"]), (5, 5))

    def test_transfer_requires_profile(self):
        with redirect_stderr(StringIO()) as error:
            self.assertEqual(main([SOURCE, "--run", "--replan", "offline", "--transfer"]), 2)
        self.assertIn("--learn", error.getvalue())

    def test_demo_executes_real_retries(self):
        with redirect_stdout(StringIO()) as output:
            demo()
        before, after = output.getvalue().split("Related experience")
        self.assertIn("t1 | retry | passed", before.split("Fresh profile")[1])
        self.assertIn("t2 | retry | passed", after)
        self.assertIn("67% overlap", after)
