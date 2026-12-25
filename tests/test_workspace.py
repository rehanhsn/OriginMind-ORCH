"""Project memory, parallel publication and provider boundaries. No live requests."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from app import delegate
from app import workspace
from tests.test_models import response
from app.usage import Meter
from app.workspace import Memory, Workspace, contributions


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "projects.sqlite3"
        database = patch("app.workspace.DATABASE", self.path)
        database.start()
        self.addCleanup(database.stop)

    def cli(self, *args, command=delegate.main, status=0):
        output, errors = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            code = command([*args, "--json"])
        self.assertEqual(code, status, errors.getvalue())
        if status:
            self.assertEqual(output.getvalue(), "")
            return errors.getvalue()
        return json.loads(output.getvalue())

    def test_parallel_artifacts_and_history_survive_reopening(self):
        first = self.cli("--workers", "2", "--project", "portfolio", "--audience", "recruiters")
        nodes = list(contributions(first["tree"]))
        self.assertEqual(len(nodes), 5)
        self.assertIn("strongest relevant skill", nodes[1]["answer"])
        self.assertIn("measurable result", nodes[3]["answer"])
        second = self.cli("--project", "portfolio", "Plan the introduction and contact")
        self.assertEqual(second["project"]["matches"], 1)
        self.assertEqual(second["project"]["audience"], "recruiters")
        intro = second["tree"]["children"][0]
        self.assertEqual(intro["previous_author"], "Content designer")
        self.assertEqual(intro["answer"], nodes[1]["answer"])
        self.assertEqual(self.cli("portfolio", "--version", "1", command=workspace.main), first)
        self.assertEqual(self.cli("portfolio", "--version", "1", "--artifact", nodes[1]["id"],
                                  command=workspace.main), nodes[1])
        history = self.cli("portfolio", "--history", command=workspace.main)
        self.assertEqual([row["version"] for row in history], [1, 2])

    def test_offline_leaf_reuses_content_even_if_template_changes(self):
        first = self.cli("--project", "demo", "Plan introduction")
        with patch.dict(delegate.TOPICS, introduction=("Lead", "Author", "Changed")):
            second = self.cli("--project", "demo", "PLAN   INTRODUCTION")
            fresh = self.cli("--project", "new", "Plan introduction")
        self.assertEqual(first["tree"]["answer"], second["tree"]["answer"])
        self.assertEqual(fresh["tree"]["answer"], "Changed")

    def test_audience_change_invalidates_prior_artifacts(self):
        self.cli("--project", "demo", "--audience", "recruiters")
        new = self.cli("--project", "demo", "--audience", "classmates")
        self.assertEqual(new["project"]["matches"], 0)
        self.assertIn("course concept", new["tree"]["answer"])
        self.assertNotIn("measurable result", new["tree"]["answer"])

    def test_failure_does_not_publish_decisions_or_partial_results(self):
        first = self.cli("--project", "demo")
        original = delegate.offline

        def fail(goal, role, *args, **kwargs):
            if role == "Layout designer":
                raise ValueError("child failed")
            return original(goal, role, *args, **kwargs)

        with patch("app.delegate.offline", fail):
            self.cli("--project", "demo", "--audience", "classmates", "--workers", "2", status=2)
        self.assertEqual(Workspace("demo").read(), (1, "general", first))

    def test_parallel_publishers_cannot_overwrite_one_another(self):
        barrier = Barrier(2, timeout=3)
        result = self.cli("--project", "demo")
        snapshot = Memory(Workspace("demo"))

        def publish(index):
            project = Workspace("demo")
            base = project.read()[0]
            barrier.wait()
            try:
                return project.publish(base, "general", dict(result, writer=index))
            except ValueError as exc:
                self.assertIn("advanced", str(exc))
                return 0

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(publish, range(2))), [0, 2])
        self.assertEqual(snapshot.version, 1)
        self.assertEqual(Workspace("demo").read()[0], 2)

    def test_duplicate_assignments_are_ambiguous(self):
        result = self.cli("--project", "demo")
        child = result["tree"]["children"][0]
        result["tree"]["children"].append(dict(child, answer="Conflicting note"))
        project = Workspace("demo")
        project.publish(1, "general", result)
        self.assertEqual(Memory(project).context(child["objective"]), {"audience": "general"})

    def test_project_context_needs_opt_in_and_is_scoped_to_current_assignment(self):
        self.cli("--project", "demo", "--audience", "classmates")
        args = ["--project", "demo", "--provider", "openai", "Plan the portfolio introduction."]
        with patch("app.delegate.load_key") as key:
            self.cli(*args, status=2)
            key.assert_not_called()
        sent = []

        def send(key, body):
            sent.append(json.loads(json.loads(body)["input"]))
            return response({"answer": "New intro", "children": []})

        client = delegate.OpenAIDelegate("test-only", send=send,
                                        meter=Meter(self.path.with_name("meter.sqlite3")))
        with patch("app.delegate.load_key", return_value="test-only"), \
                patch("app.delegate.OpenAIDelegate", return_value=client):
            self.cli(*args, "--share-memory")
        self.assertEqual(sent[0]["project"]["audience"], "classmates")
        self.assertIn("peers", sent[0]["project"]["previous_answer"])
        self.assertNotIn("project cards", json.dumps(sent))

    def test_no_project_no_storage_and_invalid_options(self):
        self.cli("--workers", "2")
        self.cli("--project", "../escape", status=2)
        self.cli("--audience", "general", status=2)
        self.assertFalse(self.path.exists())
        self.cli("missing", "--version", "1", command=workspace.main, status=2)
