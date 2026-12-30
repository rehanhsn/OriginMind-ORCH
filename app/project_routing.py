"""Compare repair strategies with real unittest runs on disposable copies."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from .metrics import timed
from .project import GOAL, edit, verify
from .project_cases import CASES, case
from .project_files import LIMIT, discovery_issues, run_tests, snapshot
from .routing import repair_plan


STRATEGIES = ("first", "together", "search")
GRADER = "test_originmind_holdout"


def candidates(strategy, paths):
    if strategy == "keep":
        return []
    if strategy == "first":
        return [paths[:1]]
    if strategy == "together":
        return [paths]
    if strategy == "search":
        return [(path,) for path in paths] + ([paths] if len(paths) > 1 else [])
    raise ValueError("Unknown repair strategy")


def grade(files, baseline, holdout, timeout):
    """Re-run the original tests with the independent checks in a fresh copy."""
    result = run_tests(GOAL, {**files, GRADER + ".py": holdout}, timeout)
    extra = [item for item in result["ids"] if item.startswith(GRADER + ".")]
    if (not extra or Counter(result["ids"]) != Counter(baseline["ids"] + extra)
            or result["skipped"] != baseline["skipped"]):
        raise ValueError("Grading requires active holdout tests and unchanged original tests")
    return result


def evaluate(name, files, edits, holdout, timeout=30):
    issues = discovery_issues(files)
    if issues:
        raise ValueError(issues[0])
    if any(Path(path).stem.casefold() == GRADER for path in files):
        raise ValueError("Reserved holdout module already exists")
    if not 1 <= len(edits) <= 4 or len({item[0] for item in edits}) != len(edits):
        raise ValueError("Supply one to four edits in distinct files")
    changes = {item[0]: edit(GOAL, files, item) for item in edits}
    paths = tuple(changes)
    baseline = timed("baseline", run_tests, GOAL, files, timeout)
    strategy, reason = timed("routing", repair_plan, len(baseline["failures"]), len(paths))

    # All policies see the same result for the same snapshot. Count logical
    # trials per policy even when the physical subprocess can be shared.
    trials = {}
    rows = {}
    for policy in (*STRATEGIES, "routed"):
        route = strategy if policy == "routed" else policy
        if baseline["passed"]:
            route = "keep"
        attempts = []
        selected = () if route == "keep" else None
        for group in candidates(route, paths):
            if group not in trials:
                staged = {**files, **{path: changes[path] for path in group}}
                result = timed("trial", run_tests, GOAL, staged, timeout)
                trials[group] = dict(files=group, passed=verify(GOAL, baseline, result),
                                     failures=result["failures"])
            attempts.append(trials[group])
            if trials[group]["passed"]:
                selected = group
                break
        rows[policy] = dict(route=route, attempts=attempts, selected=selected)

    # Freeze every choice before the first grading run. No retries after grading.
    grades = {}
    for row in rows.values():
        selected = row["selected"]
        if selected is None:
            row.update(status="blocked", grade=None)
            continue
        if selected not in grades:
            staged = {**files, **{path: changes[path] for path in selected}}
            grades[selected] = timed("grading", grade, staged, baseline, holdout, timeout)
        result = grades[selected]
        row.update(status="verified" if result["passed"] else "missed", grade=result)
    return dict(case=name, baseline=baseline, proposed=paths, reason=reason, results=rows,
                suite_runs=1 + len(trials) + len(grades))


def report(cases):
    summary = {}
    for policy in (*STRATEGIES, "routed"):
        rows = [item["results"][policy] for item in cases]
        summary[policy] = dict(
            verified=sum(row["status"] == "verified" for row in rows),
            missed=sum(row["status"] == "missed" for row in rows),
            blocked=sum(row["status"] == "blocked" for row in rows),
            trials=sum(len(row["attempts"]) for row in rows),
            files=sum(len(row["selected"] or ()) for row in rows))
    return dict(cases=cases, summary=summary, suite_runs=sum(item["suite_runs"] for item in cases))


def local(args):
    root = args.project.absolute()
    holdout = args.holdout.resolve(strict=True)
    if holdout.is_relative_to(root.resolve()) or not holdout.is_file() or holdout.suffix != ".py":
        raise ValueError("Choose a Python holdout file outside the project")
    if holdout.stat().st_size > LIMIT:
        raise ValueError("Holdout exceeds the file size limit")
    files = snapshot(root)
    result = evaluate("local", files, args.edit, holdout.read_bytes(), args.timeout)
    if snapshot(root) != files:
        raise ValueError("Project changed during evaluation")
    return result


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--case", choices=CASES, help="Run just one built-in project")
    parser.add_argument("--project", type=Path, help="Evaluate a trusted Python project")
    parser.add_argument("--edit", nargs=3, action="append", metavar=("FILE", "OLD", "NEW"))
    parser.add_argument("--holdout", type=Path, help="Separate unittest file outside the project")
    parser.add_argument("--run", action="store_true", help="Allow execution of trusted local code and tests")
    parser.add_argument("--timeout", type=int, default=30, help="Seconds per suite (1 to 300)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 300:
        parser.error("Use a timeout of 1 to 300 seconds")
    custom = (args.project, args.edit, args.holdout, args.run)
    if any(custom) and (not all(custom) or args.case):
        parser.error("Local projects require --project, --edit, --holdout and --run without --case")
    try:
        names = [args.case] if args.case else CASES
        data = report([local(args)] if args.project else
                      [evaluate(name, *case(name), args.timeout) for name in names])
    except (OSError, ValueError, SyntaxError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(data, indent=2))
        return
    for item in data["cases"]:
        row = item["results"]["routed"]
        print(f"{item['case']} -> {row['route']} ({row['status']}). {item['reason']}")
    print("\nStrategy    Verified  Missed  Blocked  Trials  Files")
    for policy, counts in data["summary"].items():
        print(f"{policy:10} {counts['verified']:9} {counts['missed']:7} {counts['blocked']:8}"
              f" {counts['trials']:7} {counts['files']:6}")
    print(f"Total suite runs with shared results: {data['suite_runs']}")
