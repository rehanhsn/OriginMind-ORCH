"""Child process for running a trusted project's unittest suite."""
import json
from pathlib import Path
import sys
import unittest


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.modules = set()
        self.root = Path.cwd()

    def startTest(self, test):
        self.ids.append(test.id())
        source = getattr(sys.modules.get(type(test).__module__), "__file__", None)
        if source and Path(source).is_relative_to(self.root):
            self.modules.add(Path(source).relative_to(self.root).as_posix())
        super().startTest(test)

    def _exc_info_to_string(self, err, test):
        # Keep tracebacks, assertion values and project output out of the report.
        return err[0].__name__


def main():
    root = Path.cwd()
    destination = Path(sys.argv[1])
    watch = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    entries = {(str(root / path), line): path for path, lines in watch.items() for line in lines}
    called = set()

    def record(frame, event, arg):
        if event == "call":
            code = frame.f_code
            path = entries.get((code.co_filename, code.co_firstlineno))
            if path:
                called.add(path)

    sys.path[:0] = [str(root), str(root / "src")]
    suite = unittest.TestLoader().discover(str(root), pattern="test*.py")
    tests = root / "tests"
    if tests.is_dir() and not (tests / "__init__.py").exists():
        suite.addTests(unittest.TestLoader().discover(str(tests), pattern="test*.py"))
    result = Results()
    if watch:
        sys.setprofile(record)
    try:
        suite.run(result)
    finally:
        if watch:
            sys.setprofile(None)
    failed = [f"{case.id()} ({error})" for case, error in result.failures + result.errors]
    failed.extend(f"{case.id()} (unexpected success)" for case in result.unexpectedSuccesses)
    skipped = [case.id() for case, _ in result.skipped + result.expectedFailures]
    report = dict(ids=sorted(result.ids), failures=failed, modules=sorted(result.modules),
                  skipped=sorted(skipped), passed=result.wasSuccessful())
    if watch:
        report.update(called=sorted(called), unused=sorted(set(watch) - called))
    destination.write_text(json.dumps(report), encoding="utf8")


if __name__ == "__main__":
    main()
