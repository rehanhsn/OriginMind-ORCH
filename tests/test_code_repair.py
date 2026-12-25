"""Real local trials with simulated OpenAI replies and temporary projects."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from app.code_repair import BROKEN, CodeWriter, canonical, offline, staged_decoder
from app.integrate import main
from tests.test_models import response
from app.usage import Meter, ModelError
from app.workspace import Workspace


CORRECT = offline(None, None, None)


class CodeTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.meter = Meter(root / "usage.sqlite3")
        self.send = Mock()
        client = CodeWriter("test-only", send=self.send, meter=self.meter)
        for setting in (patch("app.workspace.DATABASE", root / "projects.sqlite3"),
                        patch("app.integrate.CodeWriter", return_value=client),
                        patch("app.integrate.load_key", return_value="test-only")):
            setting.start()
            self.addCleanup(setting.stop)
        self.project = Workspace("lab")

    def cli(self, *args, status=0):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--json", *args])
        self.assertEqual(code, status, err.getvalue())
        if status == 3:
            self.assertFalse(out.getvalue())
            return err.getvalue()
        return json.loads(out.getvalue())

    def test_restrict_source_before_staging(self):
        for source in (None, "x" * 513, "def extract(", "import os\n" + CORRECT,
                       "@decorator\n" + CORRECT, CORRECT + "\nprint('extra')",
                       CORRECT.replace("row[field]", "row.get(field)"),
                       CORRECT + "\nwhile True: pass"):
            with self.subTest(source=source), patch("app.code_repair.subprocess.run") as run:
                with self.assertRaises(ValueError):
                    with staged_decoder(source):
                        self.fail("Unexpected acceptance")
                run.assert_not_called()
        self.assertEqual(canonical("# comment\n" + CORRECT), CORRECT)

    def test_isolated_interpreter_and_cleanup(self):
        with patch("app.code_repair.subprocess.run") as run:
            run.return_value.stdout = "[9]"
            with staged_decoder(CORRECT) as decode:
                self.assertEqual(decode({"users": [{"id": 9}]}, "users", "id"), [9])
                args, kwargs = run.call_args
                folder = Path(kwargs["cwd"])
                self.assertTrue(folder.is_dir())
                self.assertIn("-I", args[0])
                self.assertNotIn("OPENAI_API_KEY", kwargs["env"])
                self.assertEqual(kwargs["timeout"], 5)
            self.assertFalse(folder.exists())

    def test_model_receives_actual_failure_and_retries_overfit_fix(self):
        overfit = BROKEN.replace("'id'", "'user_id'")
        self.send.side_effect = [response({"source": overfit}), response({"source": CORRECT})]
        result = self.cli("--repair-code", "openai")
        self.assertTrue(result["accepted"])
        self.assertEqual(self.meter.requests, 2)
        first, second = [json.loads(c.args[1]) for c in self.send.call_args_list]
        self.assertFalse(first["store"])
        self.assertTrue(first["text"]["format"]["strict"])
        self.assertEqual(json.loads(first["input"])["source"], BROKEN)
        retry = json.loads(second["input"])
        self.assertEqual(retry["source"], overfit)
        self.assertEqual([c["name"] for c in retry["failures"]], ["alternate key", "mixed types"])
        final = result["code_repair"]["attempts"][-1]
        self.assertEqual(len(final["checks"]), 9)
        self.assertTrue(all(c["passed"] for c in final["checks"]))

    def test_unsafe_output_is_rejected_and_does_not_replace_prior_revision(self):
        first = self.cli("--project", "lab", "--execute")
        self.send.return_value = response({"source": "import os\n" + CORRECT})
        failed = self.cli("--project", "lab", "--repair-code", "openai",
                          "--max-proposals", "1", status=1)
        self.assertFalse(failed["accepted"])
        self.assertIsNone(failed["code_repair"]["source"])
        self.assertIn("rejected", failed["code_repair"]["attempts"][-1])
        self.assertEqual(self.project.read()[2], first)

    def test_identical_proposal_stops_billing(self):
        self.send.return_value = response({"source": BROKEN})
        result = self.cli("--repair-code", "openai", status=1)
        self.assertEqual(result["code_repair"]["status"], "stalled")
        self.assertEqual(self.meter.requests, 1)

    def test_offline_publish_replay_and_tampering(self):
        first = self.cli("--repair-code", "offline", "--project", "lab")
        self.assertEqual(first["code_repair"]["source"], CORRECT)
        self.assertEqual(first["code_repair"]["suites"], 2)
        replay = self.cli("--project", "lab", "--id-field", "other_id")
        self.assertTrue(replay["accepted"])
        self.assertEqual(replay["code_repair"]["proposals"], 0)
        replay["code_repair"]["source"] = BROKEN
        replay["code_repair"]["attempts"][-1]["source"] = BROKEN
        with self.assertRaisesRegex(ValueError, "verification"):
            self.project.publish(2, "general", replay)
        del replay["code_repair"]
        with self.assertRaisesRegex(ValueError, "source verification"):
            self.project.publish(2, "general", replay)
        self.assertEqual(len(self.project.history()), 2)
        self.send.assert_not_called()

    def test_no_api_on_failed_prerequisite_or_zero_budget(self):
        for args in (["--max-revisions", "0"], ["--max-repairs", "0"], ["--max-proposals", "0"]):
            self.cli("--repair-code", "openai", *args, status=1)
        self.send.assert_not_called()

    def test_model_failure_stops_without_publishing(self):
        self.send.side_effect = ModelError("Request failed")
        err = self.cli("--project", "lab", "--repair-code", "openai", status=3)
        self.assertIn("API requests: 1", err)
        self.assertFalse(self.project.history())
