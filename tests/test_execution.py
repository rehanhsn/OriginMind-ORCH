"""Real loopback and SQLite checks with a temporary Phase 8 workspace."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from app.execution import execute
from app.integrate import EXAMPLE, RUNTIME, main
from app.integration import integrate, revise
from app.workspace import Workspace


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.spec = json.loads(EXAMPLE.read_text())
        self.contract = integrate(self.spec)
        self.settings = json.loads(RUNTIME.read_text())

    def test_real_failures_drive_parallel_repairs_and_retest(self):
        initial = deepcopy(self.settings)
        barrier = Barrier(2, timeout=3)

        def editor(goal, role, current, edit):
            barrier.wait()
            return revise(goal, role, current, edit)

        report = execute(self.contract, self.settings, editor=editor)
        first, last = report["runs"]
        self.assertEqual(first["settings"], initial)
        self.assertEqual(self.settings, initial)
        self.assertEqual(first["repairs"], {"Backend": {"write_key": "users"},
                                           "Database": {"order": "asc"}})
        self.assertEqual([c["actual"] for c in first["checks"]],
                         [[10, 2], [2, 10], 200, ["items"], None, 404])
        self.assertEqual([c["actual"] for c in last["checks"]],
                         [[2, 10], [2, 10], 200, ["users"], [2, 10], 404])
        self.assertEqual(report["calls"], {"Tester": 2, "Verifier": 2, "Frontend": 0,
                                           "Backend": 1, "Database": 1})
        self.assertEqual(report["status"], "passed")

    def test_matching_client_and_server_can_still_break_public_response_format(self):
        self.settings["Frontend"]["read_key"] = "items"
        self.settings["Database"]["order"] = "asc"
        first = execute(self.contract, self.settings)["runs"][0]
        self.assertTrue(first["checks"][4]["passed"])
        self.assertEqual(set(first["repairs"]), {"Frontend", "Backend"})

    def test_custom_contract_and_supported_identifiers(self):
        for kind in ["integer", "string", "uuid"]:
            with self.subTest(kind=kind):
                self.spec["requirements"].update(id_type=kind, endpoint="/v2/users", id_field="uid")
                result = integrate(self.spec)
                report = execute(result, self.settings, workers=1)
                self.assertEqual(report["status"], "passed")
                clean = execute(result, report["settings"], max_repairs=0)
                self.assertEqual(len(clean["runs"]), 1)
                self.assertEqual(clean["status"], "passed")

    def test_unexplained_end_to_end_failure_stops_without_guessing(self):
        settings = execute(self.contract, self.settings)["settings"]
        with patch("app.execution.decode", side_effect=[[2, 10], [10, 2]]):
            report = execute(self.contract, settings)
        self.assertEqual(report["status"], "unresolved")
        self.assertFalse(report["runs"][0]["repairs"])

    def test_unchanged_editor_stops_and_does_not_mutate_evidence(self):
        def unchanged(goal, role, settings, changes):
            changes.clear()
            return settings

        report = execute(self.contract, self.settings, editor=unchanged, max_repairs=2)
        self.assertEqual(report["status"], "unresolved")
        self.assertEqual(len(report["runs"]), 2)
        self.assertEqual(report["runs"][0]["repairs"]["Database"], {"order": "asc"})

    def test_invalid_runtime_rejected_before_network(self):
        with patch("app.execution.serve") as server:
            for bad in ({"order": "other"}, {"order": "asc", "extra": "data"}, None):
                self.settings["Database"] = bad
                with self.assertRaises(ValueError):
                    execute(self.contract, self.settings)
            server.assert_not_called()


class ExecutionWorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db = patch("app.workspace.DATABASE", Path(temp.name) / "projects.sqlite3")
        db.start()
        self.addCleanup(db.stop)
        self.project = Workspace("demo")

    def cli(self, *args, expected=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = main(["--project", "demo", "--json", *args])
        self.assertEqual(status, expected, err.getvalue())
        return json.loads(out.getvalue())

    def test_failed_contract_prevents_execution(self):
        with patch("app.integrate.execute") as run:
            result = self.cli("--execute", "--max-revisions", "0", expected=1)
            run.assert_not_called()
        self.assertNotIn("execution", result)
        self.assertFalse(self.project.history())

    def test_upgrade_phase_nine_and_reuse_repairs_without_downgrade(self):
        original = self.cli()
        self.assertNotIn("execution", original)
        failed = self.cli("--execute", "--max-repairs", "0", expected=1)
        self.assertFalse(failed["accepted"])
        self.assertEqual(self.project.read()[2], original)
        repaired = self.cli("--execute")
        reused = self.cli("--endpoint", "/v2/users")
        self.assertEqual(len(reused["execution"]["runs"]), 1)
        self.assertEqual(reused["execution"]["settings"], repaired["execution"]["settings"])
        with self.assertRaisesRegex(ValueError, "requires execution"):
            self.project.publish(3, "general", original)
        self.assertEqual(self.project.read()[0], 3)

    def test_storage_rejects_stale_success_even_if_settings_and_history_match(self):
        result = self.cli("--execute")
        report = result["execution"]
        report["settings"]["Database"]["order"] = "desc"
        report["runs"][-1]["settings"] = deepcopy(report["settings"])
        with self.assertRaisesRegex(ValueError, "evidence"):
            self.project.publish(1, "general", result)
        self.assertEqual(len(self.project.history()), 1)

    def test_infrastructure_failure_never_publishes(self):
        with patch("app.execution.serve", side_effect=OSError), redirect_stderr(StringIO()):
            self.assertEqual(main(["--project", "demo", "--execute"]), 3)
        self.assertFalse(self.project.history())
