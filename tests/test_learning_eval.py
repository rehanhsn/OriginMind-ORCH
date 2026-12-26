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
        self.assertEqual(len(rows), 72)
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
        for mode, expected in zip(evaluation.MODES, (7, 8, 9, 8, 8, 8), strict=True):
            stats = self.report["summary"][mode]
            self.assertEqual((stats["recovered"], stats["attempts"]), (expected, 12))
            self.assertEqual((stats["passed"], stats["tasks"]), (expected + 2, 24))
            self.assertEqual((stats["completed"], stats["plans"]), (2, 12))
            self.assertAlmostEqual(stats["retry_rate"], expected / 12)
            self.assertEqual(stats["planner_calls"], 10 if mode in ("exact", "transfer") else 12)
            self.assertGreaterEqual(stats["median_ms"], 0)
            for metric in ("api_calls", "input_tokens", "output_tokens", "estimated_usd"):
                self.assertEqual(stats[metric], 0)

    def test_transfer_can_help_or_hurt_on_unseen_pairs(self):
        for mode, wins in zip(evaluation.MODES, (4, 4, 5, 4, 4, 4), strict=True):
            stats = self.report["unfamiliar"][mode]
            self.assertEqual((stats["recovered"], stats["attempts"]), (wins, 8))
        groups = self.report["groups"]
        self.assertEqual(groups["related cards"]["transfer"]["recovered"], 2)
        self.assertEqual(groups["reversed outcomes"]["transfer"]["recovered"], 0)
        self.assertEqual(groups["reversed outcomes"]["confidence"]["recovered"], 1)
        self.assertEqual(groups["weak overlap"]["transfer"]["recovered"], 1)

    def test_balanced_challenges_use_the_same_inputs_and_separate_history(self):
        for name, report in self.report["challenges"].items():
            self.assertEqual(len(report["rows"]), 48)
            expected = [True, True, name == "consistent"]
            self.assertEqual(report["training"][evaluation.GOOD], expected)
            self.assertEqual(report["training"][evaluation.BAD], [not x for x in expected])
            for case in evaluation.challenges():
                block = [r for r in report["rows"] if r["group"] == case.group
                         and r["actions"] == case.actions and r["persistent"] == case.persistent]
                self.assertCountEqual([r["mode"] for r in block], evaluation.MODES)
                self.assertTrue(all(len(r["retried"]) == r["budget"] == 1 for r in block))
            for mode in evaluation.MODES:
                self.assertEqual(report["summary"][mode]["recovered"], 4)

    def test_contradictions_neutralize_preference_in_both_directions(self):
        strong = self.report["challenges"]["consistent"]["groups"]
        mixed = self.report["challenges"]["contradictory"]["groups"]
        for source in ("exact", "related"):
            for direction, wins in (("usual", 2), ("reversed", 0)):
                group = f"{source} {direction}"
                self.assertEqual(strong[group]["confidence"]["recovered"], wins)
                self.assertEqual(mixed[group]["confidence"]["recovered"], 1)
                self.assertEqual(mixed[group]["transfer"]["recovered"], wins)

    def test_manifest_change_and_silent_reversal_use_identical_outages(self):
        visible = self.report["environments"]["unseen release"]
        silent = self.report["challenges"]["consistent"]
        self.assertEqual(visible["training"], silent["training"])
        self.assertEqual(len(visible["rows"]), 48)
        for before, after in zip(silent["rows"], visible["rows"], strict=True):
            for key in ("mode", "actions", "persistent", "budget"):
                self.assertEqual(before[key], after[key])
            self.assertEqual(after["release"], "B")
            if after["mode"] in ("environment", "runtime"):
                self.assertEqual(before["environment"]["changed"], [])
                self.assertEqual(after["environment"]["changed"], ["dependencies"])
                self.assertFalse(after["environment"]["known"])
                self.assertFalse(after["history"][0]["reused"])
                self.assertEqual(after["planner_calls"], 1)
            else:
                self.assertEqual(before["retried"], after["retried"])
        for kind in ("exact", "related"):
            for label, previous in (("usual", 2), ("reversed", 0)):
                group = f"{kind} {label}"
                self.assertEqual(silent["groups"][group]["environment"]["recovered"], previous)
                self.assertEqual(visible["groups"][group]["environment"]["recovered"], 1)

    def test_both_releases_have_separate_history_in_environment_mode(self):
        report = self.report["environments"]["known releases"]
        self.assertEqual(len(report["rows"]), 24)
        self.assertEqual(report["training_by_release"]["B"][evaluation.GOOD], [False] * 3)
        for case in evaluation.revisits():
            block = [r for r in report["rows"] if r["release"] == case.release
                     and r["actions"] == case.actions and r["persistent"] == case.persistent]
            self.assertCountEqual([r["mode"] for r in block], evaluation.MODES)
            scoped = next(r for r in block if r["mode"] == "environment")
            self.assertTrue(scoped["environment"]["known"])
            self.assertTrue(scoped["history"][0]["reused"])
            self.assertEqual(scoped["recoveries"], 1)
        for mode, stats in report["summary"].items():
            self.assertEqual(stats["recovered"], 4 if mode in ("environment", "runtime") else 2)
            self.assertIsNone(report["unfamiliar"][mode]["median_ms"])

    def test_all_modes_face_matching_runtime_events(self):
        for label, cases in (("mid-run switch", evaluation.switches),
                             ("unexpected retry", evaluation.surprises)):
            rows = self.report["runtime"][label]["rows"]
            self.assertEqual(len(rows), 24)
            for case in cases():
                matching = [row for row in rows if row["actions"] == case.actions
                            and row["group"] == case.group and row["release"] == case.release
                            and row["switch_to"] == case.switch_to and row["persistent"] == case.persistent]
                self.assertCountEqual([r["mode"] for r in matching], evaluation.MODES)
                for row in matching:
                    self.assertEqual(len(row["retried"]), case.budget)
                    if row["mode"] == "runtime":
                        if case.switch_to:
                            self.assertEqual(row["samples"][0]["changed"], ["dependencies"])
                            self.assertEqual(row["recoveries"], 1)
                        else:
                            self.assertTrue(row["samples"][-2]["unexpected"])
                            self.assertFalse(row["history"][-1]["reused"])
                    else:
                        self.assertEqual(row["samples"], [])

    def test_runtime_can_help_and_hurt_without_a_visible_signal(self):
        groups = self.report["runtime"]["unexpected retry"]["groups"]
        for group, startup_wins in (("shared reversal", 0), ("isolated failure", 2)):
            self.assertEqual(groups[group]["environment"]["recovered"], startup_wins)
            self.assertEqual(groups[group]["runtime"]["recovered"], 1)

    def test_overall_totals_exclude_training(self):
        for mode, expected in zip(evaluation.MODES, (25, 26, 27, 26, 26, 30), strict=True):
            stats = self.report["overall"][mode]
            self.assertEqual((stats["plans"], stats["tasks"], stats["attempts"]), (48, 100, 52))
            self.assertEqual(stats["recovered"], expected)
            self.assertEqual(stats["completed"], 2)

    def test_controls_and_json(self):
        for mode in evaluation.MODES:
            healthy = self.report["groups"]["healthy"][mode]
            self.assertIsNone(healthy["retry_rate"])
            self.assertEqual(healthy["attempts"], 0)
            self.assertEqual(self.report["groups"]["two retries"][mode]["recovered"], 2)
        with patch.object(evaluation, "benchmark", return_value=self.report), redirect_stdout(StringIO()) as out:
            evaluation.main(["--json"])
        self.assertEqual(json.loads(out.getvalue())["summary"], self.report["summary"])
