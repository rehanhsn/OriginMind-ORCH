"""Test live routing with simulated replies and an isolated meter."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

from app import cli, live_routing as routing
from app.usage import Budget, Meter, ModelError
from tests.test_models import LocalTest, response


REPEAT = routing.EXAMPLES["map-repeat"]
FIX = "Press F1 to show or hide map."
PASS = {"findings": [], "alternative": ""}


def pick(strategy):
    return response(dict(strategy=strategy, reason="Check the press count."))


def reject(fix):
    return response(dict(findings=[dict(category="action", quote="twice", fix=fix)], alternative=FIX))


class OfflineTests(unittest.TestCase):
    def test_offline_default_has_no_model_choice_or_charges(self):
        with patch("app.live_routing.load_key", side_effect=AssertionError), \
                redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main(["live-routing", "--json"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["mode"], "offline")
        self.assertEqual(report["actual_usage"]["api_calls"], 0)
        self.assertEqual(report["cheapest_correct"], ["D"])
        self.assertEqual(list(report["routes"]), ["local"])
        self.assertEqual(report["routes"]["local"]["answer"], FIX)
        self.assertEqual(report["fixed"]["C"]["status"], "wrong")

    def test_live_flag_must_be_explicit_and_case_must_be_known(self):
        with patch("app.live_routing.load_key", side_effect=AssertionError), redirect_stderr(StringIO()):
            for args in (["--li"], ["--live", "--case", "private.txt"]):
                with self.assertRaises(SystemExit) as stop:
                    cli.main(["live-routing", *args])
                self.assertEqual(stop.exception.code, 2)

    def test_valid_and_invalid_neighbors_take_different_routes(self):
        valid = routing.compare(routing.EXAMPLES["count-valid"])
        invalid = routing.compare(routing.EXAMPLES["count-invalid"])
        self.assertEqual(valid["routes"]["local"]["strategy"], "A")
        self.assertEqual(valid["routes"]["local"]["answer"], valid["draft"])
        self.assertEqual(invalid["routes"]["local"]["strategy"], "D")
        self.assertEqual(invalid["routes"]["local"]["status"], "correct")


class ModelRoutingTests(LocalTest):
    def setUp(self):
        super().setUp()
        self.client = routing.RoutingRoles("test-only", meter=self.meter, send=self.send)

    def test_decision_before_reviews_without_leaking_labels_or_repeating_calls(self):
        self.send.side_effect = [pick("C"), response(PASS), response(PASS), response(dict(draft=FIX))]
        data = routing.compare(REPEAT, self.client)
        requests = [json.loads(call.args[1]) for call in self.send.call_args_list]
        self.assertEqual([r["text"]["format"]["name"] for r in requests],
                         ["router", "self_review", "reviewer", "writer"])
        self.assertEqual(json.loads(requests[0]["input"]), dict(goal=REPEAT.task.goal, draft=REPEAT.draft))
        self.assertEqual(json.loads(requests[2]["input"]), json.loads(requests[0]["input"]))
        local, model = data["routes"]["local"], data["routes"]["model"]
        self.assertEqual(local["strategy"], "D")
        self.assertEqual(local["status"], "correct")
        self.assertEqual(model["status"], "wrong")
        self.assertIsNone(model["extra_usd"])
        self.assertEqual(model["decision"]["api_calls"], 1)
        self.assertEqual(model["usage"]["api_calls"], 2)
        self.assertEqual(model["answer"], data["fixed"]["C"]["answer"])
        self.assertEqual(data["actual_usage"]["api_calls"], 4)
        self.assertEqual(data["actual_usage"]["estimated_usd"], 0.00008)
        self.assertEqual(data["actual_usage"]["output_tokens"], 80)

    def test_matching_choices_include_selector_overhead_once(self):
        self.send.side_effect = [pick("A"), response(PASS), response(PASS), response(dict(draft=FIX))]
        data = routing.compare(routing.EXAMPLES["map-once"], self.client)
        self.assertEqual(data["cheapest_correct"], ["A"])
        self.assertEqual(data["routes"]["local"]["usage"]["api_calls"], 0)
        self.assertEqual(data["routes"]["model"]["extra_usd"], 0.00002)
        self.assertEqual(data["actual_usage"]["api_calls"], 4)

    def test_replay_compact_answer_scores_meaning_but_exact_delivery_stays_strict(self):
        answer = "F1: Show or hide map."
        self.send.side_effect = [pick("B"), reject("Remove twice."), response(PASS),
                                 response(dict(draft=answer)), response(dict(draft=answer))]
        data = routing.compare(REPEAT, self.client)
        self.assertEqual(data["routes"]["model"]["answer"], answer)
        self.assertEqual(data["routes"]["model"]["status"], "correct")
        self.assertEqual(data["fixed"]["D"]["status"], "withheld")
        self.assertEqual(data["cheapest_correct"], ["B"])

    def test_identical_edits_are_shared_and_verifier_can_block_delivery(self):
        self.send.side_effect = [pick("D"), reject("Remove it."), reject("Remove it."),
                                 response(dict(draft=FIX)), response(dict(draft=REPEAT.draft))]
        data = routing.compare(REPEAT, self.client)
        self.assertEqual(data["actual_usage"]["api_calls"], 5)
        self.assertEqual(data["cheapest_correct"], ["B", "C"])
        for decision in data["routes"].values():
            self.assertEqual(decision["status"], "withheld")
            self.assertIsNone(decision["answer"])
            self.assertIsNone(decision["extra_usd"])

    def test_maximum_six_requests_and_no_correct_answer(self):
        self.send.side_effect = [pick("B"), reject("One press."), reject("Drop it.")] + [
            response(dict(draft=REPEAT.draft)) for _ in range(3)]
        with patch("app.live_routing.load_key", return_value="test-only"), \
                patch("app.live_routing.RoutingRoles", return_value=self.client), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            self.assertEqual(cli.main(["--metrics-json", "live-routing", "--live", "--json"]), 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data["mode"], "live")
        self.assertEqual(data["cheapest_correct"], [])
        self.assertEqual(data["actual_usage"]["api_calls"], 6)
        self.assertEqual(data["routes"]["model"]["usage"]["api_calls"], 3)
        metrics = json.loads(err.getvalue())
        self.assertEqual(metrics["roles"]["router"]["api_calls"], 1)
        self.assertEqual(data["actual_usage"]["estimated_usd"], metrics["estimated_usd"])

    def test_insufficient_budget_stops_before_first_request(self):
        for budget in (Budget(requests=5), Budget(run=5_999_999)):
            self.client.meter = Meter(self.path, budget)
            with self.assertRaisesRegex(ModelError, "six"):
                routing.compare(REPEAT, self.client)
        self.send.assert_not_called()

    def test_invalid_selection_stops_before_review(self):
        for reply in (pick("Z"), pick([]), response(dict(strategy="A", reason=""))):
            self.send.return_value = reply
            with self.assertRaisesRegex(ModelError, "strategy"):
                routing.compare(REPEAT, self.client)
            self.assertEqual(self.send.call_count, 1)
            self.send.reset_mock()
            self.client.meter = Meter(self.path)

    def test_model_failure_does_not_publish_a_partial_comparison(self):
        self.send.side_effect = [pick("B"), ModelError("Request failed")]
        with patch("app.live_routing.load_key", return_value="test-only"), \
                patch("app.live_routing.RoutingRoles", return_value=self.client), \
                redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            self.assertEqual(cli.main(["live-routing", "--live", "--json"]), 3)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("Unconfirmed usage reserved", err.getvalue())
        self.assertEqual(self.send.call_count, 2)
