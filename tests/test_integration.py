"""Offline interface checks, scoped edits and publication guarantees."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from app.integrate import EXAMPLE, main
from app.integration import checked_spec, integrate, render, revise
from app.workspace import Memory, Workspace


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(EXAMPLE.read_text())
        self.ambiguous = EXAMPLE.with_name("ambiguous.json")

    def test_only_affected_owners_edit_in_parallel_then_verifier_rechecks(self):
        before = deepcopy(self.spec)
        gate = Barrier(2, timeout=3)

        def editor(goal, role, artifact, changes):
            gate.wait()
            return revise(goal, role, artifact, changes)

        result = integrate(self.spec, editor=editor)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["calls"], 4)
        first, second = result["history"]
        self.assertEqual(first["artifacts"], before["artifacts"])
        self.assertEqual([issue["owners"] for issue in first["findings"]],
                         [["Frontend"], ["Database"], ["Database"]])
        self.assertEqual(second["findings"], [])
        self.assertEqual([n["calls"] for n in result["tree"]["children"]], [1, 0, 1])
        self.assertEqual(self.spec, before)
        self.assertEqual(checked_spec(result)["artifacts"], second["artifacts"])

    def test_already_compatible_input_requires_no_edit(self):
        spec = checked_spec(integrate(self.spec))
        spec["requirements"] = {}
        result = integrate(spec)
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["status"], "verified")

    def test_every_owner_agrees_but_violates_explicit_rule(self):
        spec = checked_spec(integrate(self.spec))
        spec["requirements"]["id_type"] = "uuid"
        result = integrate(spec, workers=1)
        self.assertEqual(result["history"][0]["findings"][0]["owners"],
                         ["Frontend", "Backend", "Database"])
        self.assertEqual(result["calls"], 5)
        self.assertEqual(result["status"], "verified")

    def test_cannot_vote_or_apply_partial_fixes(self):
        del self.spec["requirements"]["id_field"]
        result = integrate(self.spec)
        self.assertEqual(result["status"], "needs decision")
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["history"][0]["findings"][1]["owners"], [])

    def test_missing_field_requires_a_rule(self):
        del self.spec["artifacts"]["Frontend"]["endpoint"]
        self.assertEqual(integrate(self.spec)["status"], "verified")
        del self.spec["requirements"]["endpoint"]
        self.assertEqual(integrate(self.spec)["status"], "needs decision")

    def test_unchanged_and_incorrect_edits_cannot_pass(self):
        unchanged = integrate(self.spec, editor=lambda g, r, a, c: a, max_revisions=2)
        self.assertEqual(unchanged["status"], "stalled")
        self.assertEqual(len(unchanged["history"]), 2)

        def wrong(goal, role, artifact, changes):
            if role == "Frontend":
                changes["endpoint"] = "/wrong"
            return revise(goal, role, artifact, changes)

        failed = integrate(self.spec, editor=wrong)
        self.assertEqual(failed["status"], "revision limit")
        self.assertEqual(failed["history"][-1]["findings"][0]["expected"], "/api/users")

    def test_editor_cannot_change_unassigned_fields(self):
        def bad(goal, role, artifact, changes):
            return dict(artifact, id_type="uuid")

        with self.assertRaisesRegex(ValueError, "unassigned"):
            integrate(self.spec, editor=bad)

    def test_malformed_inputs(self):
        for bad in ({"id_type": "float"}, {"endpoint": 42}, {"path": "/users"}):
            with self.assertRaises(ValueError):
                integrate(dict(self.spec, requirements=bad))
        with self.assertRaises(ValueError):
            integrate(self.spec, max_revisions=3)
        del self.spec["artifacts"]["Database"]
        with self.assertRaises(ValueError):
            integrate(self.spec)


class PublicationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "projects.sqlite3"
        db = patch("app.workspace.DATABASE", self.path)
        db.start()
        self.addCleanup(db.stop)
        self.project = Workspace("users")

    def run_cli(self, *args, status=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(main(["--project", "users", "--json", *args]), status,
                             err.getvalue())
        if status == 2:
            return err.getvalue()
        return json.loads(out.getvalue())

    def test_failed_update_preserves_previous_revision(self):
        first = self.run_cli()
        failed = self.run_cli("--endpoint", "/v2/users", "--max-revisions", "0", status=1)
        self.assertEqual(failed["status"], "revision limit")
        self.assertEqual(self.project.read()[2], first)
        second = self.run_cli("--endpoint", "/v2/users")
        self.assertEqual(second["project"]["version"], 2)
        self.assertEqual(second["history"][0]["artifacts"], first["history"][-1]["artifacts"])
        self.assertEqual(self.project.read(1)[2], first)
        with self.assertRaisesRegex(ValueError, "interface"):
            Memory(self.project)

    def test_ambiguous_then_explicit_decision_and_later_inheritance(self):
        args = ["--spec", str(EXAMPLE.with_name("ambiguous.json"))]
        self.assertEqual(self.run_cli(*args, status=1)["status"], "needs decision")
        self.assertFalse(self.project.history())
        self.run_cli(*args, "--id-field", "id")
        result = self.run_cli(*args)
        self.assertEqual(result["requirements"]["id_field"], "id")

    def test_storage_rechecks_even_when_status_says_verified(self):
        result = self.run_cli()
        node = result["tree"]["children"][0]
        node["artifact"]["endpoint"] = "/broken"
        node["answer"] = render(node["artifact"])
        with self.assertRaisesRegex(ValueError, "unverified"):
            self.project.publish(1, "general", result)
        self.assertEqual(self.project.read()[0], 1)

    def test_duplicate_spec_keys_rejected(self):
        path = self.path.with_name("duplicate.json")
        path.write_text('{"goal":"A","goal":"B"}')
        self.assertIn("Duplicate", self.run_cli("--spec", str(path), status=2))
        self.assertFalse(self.project.history())
