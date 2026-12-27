"""Child process for running a trusted project's unittest suite."""
import json
from pathlib import Path
import sys
import unittest


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.ids = []

    def startTest(self, test):
        self.ids.append(test.id())
        super().startTest(test)

    def _exc_info_to_string(self, err, test):
        # Keep tracebacks, assertion values and project output out of the report.
        return err[0].__name__


def main():
    root = Path.cwd()
    destination = Path(sys.argv[1])
    sys.path[:0] = [str(root), str(root / "src")]
    suite = unittest.TestLoader().discover(str(root), pattern="test*.py")
    tests = root / "tests"
    if tests.is_dir() and not (tests / "__init__.py").exists():
        suite.addTests(unittest.TestLoader().discover(str(tests), pattern="test*.py"))
    result = Results()
    suite.run(result)
    failed = [f"{case.id()} ({error})" for case, error in result.failures + result.errors]
    failed.extend(f"{case.id()} (unexpected success)" for case in result.unexpectedSuccesses)
    skipped = [case.id() for case, _ in result.skipped + result.expectedFailures]
    destination.write_text(json.dumps(dict(ids=sorted(result.ids), failures=failed,
                                          skipped=sorted(skipped), passed=result.wasSuccessful())),
                           encoding="utf8")


if __name__ == "__main__":
    main()
