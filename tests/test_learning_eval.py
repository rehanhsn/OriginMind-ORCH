"""Check matching, isolation and honest denominators in the offline comparison."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import learning_eval as evaluation


class LearningBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "personal.db"
            with patch("app.recovery.DATABASE", path), \
                    patch("app.recovery.Replanner", side_effect=AssertionError), \
                    patch("urllib.request.urlopen", side_effect=AssertionError):
                cls.report = evaluation.benchmark()
            cls.personal_touched = path.exists()

    def test_all_modes_receive_the_same_outages_and_budget(self):
        rows = self.report["rows"]
        self.assertEqual(len(rows), 36)
        for case in evaluation.cases():
            block = [r for r in rows if r["group"] == case.group and r["actions"] == case.actions]
            self.assertCountEqual([r["mode"] for r in block], evaluation.MODES)
            for row in block:
                self.assertEqual(row["persistent"], case.persistent)
                self.assertEqual(row["budget"], case.budget)
                self.assertLessEqual(len(row["retried"]), case.budget)
                self.assertEqual(row["healthy"], case.healthy)

    def test_both_orders_and_no_position_advantage(self):
        for name, scores in self.report["groups"].items():
            if name in ("healthy", "two retries"):
                continue
            rows = [r for r in self.report["rows"] if r["group"] == name and r["mode"] == "none"]
            self.assertEqual(rows[0]["actions"], rows[1]["actions"][::-1])
            self.assertEqual(rows[0]["persistent"], rows[1]["persistent"])
            self.assertEqual(scores["none"]["recovered"], 1)

    def test_history_is_frozen_and_private(self):
        self.assertFalse(self.personal_touched)
        self.assertEqual(self.report["training"], {evaluation.GOOD: [True, True],
                                                   evaluation.BAD: [False, False]})
        for row in self.report["rows"]:
            if not row["history"]:
                continue
            first = row["history"][0]
            if row["mode"] == "none":
                self.assertIsNone(first)
                continue
            for stats in first["candidates"].values():
                self.assertEqual(stats["trials"], 2 if row["group"] == "familiar" else 0)
                if row["mode"] == "exact":
                    self.assertNotIn("related", stats)

    def test_counts_include_unsuccessful_attempts_and_stopped_plans(self):
        for mode, expected in zip(evaluation.MODES, (7, 8, 9)):
            stats = self.report["summary"][mode]
            self.assertEqual((stats["recovered"], stats["attempts"]), (expected, 12))
            self.assertEqual((stats["passed"], stats["tasks"]), (expected + 2, 24))
            self.assertEqual((stats["completed"], stats["plans"]), (2, 12))
            self.assertAlmostEqual(stats["retry_rate"], expected / 12)
            self.assertEqual(stats["planner_calls"], 12 if mode == "none" else 10)
            self.assertGreaterEqual(stats["median_ms"], 0)
            for metric in ("api_calls", "input_tokens", "output_tokens", "estimated_usd"):
                self.assertEqual(stats[metric], 0)

    def test_transfer_can_help_or_hurt_on_unseen_pairs(self):
        for mode, wins in zip(evaluation.MODES, (4, 4, 5)):
            stats = self.report["unfamiliar"][mode]
            self.assertEqual((stats["recovered"], stats["attempts"]), (wins, 8))
        groups = self.report["groups"]
        self.assertEqual(groups["related cards"]["transfer"]["recovered"], 2)
        self.assertEqual(groups["reversed outcomes"]["transfer"]["recovered"], 0)
        self.assertEqual(groups["weak overlap"]["transfer"]["recovered"], 1)

    def test_controls_and_json(self):
        for mode in evaluation.MODES:
            healthy = self.report["groups"]["healthy"][mode]
            self.assertIsNone(healthy["retry_rate"])
            self.assertEqual(healthy["attempts"], 0)
            self.assertEqual(self.report["groups"]["two retries"][mode]["recovered"], 2)
        with patch.object(evaluation, "benchmark", return_value=self.report), redirect_stdout(StringIO()) as out:
            evaluation.main(["--json"])
        self.assertEqual(json.loads(out.getvalue())["summary"], self.report["summary"])
