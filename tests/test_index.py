"""Exercise the repository's publishing helper offline."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


@unittest.skipUnless((Path(__file__).resolve().parents[1] / "tools/check_index.py").is_file(),
                     "Publishing workflow is only in the Git checkout")
class IndexTests(unittest.TestCase):
    def install(self, results):
        from tools import check_index
        command = ["pip", "install", "--require-hashes"]
        with patch.object(check_index.subprocess, "run", side_effect=results) as run, \
                patch.object(check_index.time, "sleep") as sleep, \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.run_pip = run
            self.wait = sleep
            check_index.install(command, Path("."), "0.5.0")

    def test_delayed_listing_preserves_the_pinned_command(self):
        missing = subprocess.CompletedProcess([], 1, stderr="No matching distribution found for originmind==0.5.0")
        self.install([missing, subprocess.CompletedProcess([], 0, stderr="")])
        self.assertEqual(self.run_pip.call_count, 2)
        self.assertEqual(self.run_pip.call_args_list[0], self.run_pip.call_args_list[1])
        self.wait.assert_called_once_with(10)

    def test_never_retry_a_hash_failure(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.install([subprocess.CompletedProcess([], 1, stderr="Hashes do not match")])
        self.wait.assert_not_called()

    def test_stop_after_six_attempts(self):
        missing = subprocess.CompletedProcess([], 1, stderr="No matching distribution found for originmind==0.5.0")
        with self.assertRaises(subprocess.CalledProcessError):
            self.install([missing] * 6)
        self.assertEqual(self.run_pip.call_count, 6)
        self.assertEqual(self.wait.call_count, 5)
