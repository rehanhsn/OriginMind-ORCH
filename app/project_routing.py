"""Compare repair strategies with real unittest runs on disposable copies."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import subprocess
from time import monotonic

from .metrics import timed
from .project import GOAL, edit, verify
from .project_cases import CASES, case, challenge
from .project_files import LIMIT, discovery_issues, run_tests, snapshot
from .routing import repair_plan


STRATEGIES = ("first", "together", "search")
GRADER = "test_originmind_holdout"
PROBE = "test_originmind_challenge"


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


def grade(files, baseline, holdout, timeout, module=GRADER):
    """Re-run the original tests with the independent checks in a fresh copy."""
    result = run_tests(GOAL, {**files, module + ".py": holdout}, timeout)
    extra = [item for item in result["ids"] if item.startswith(module + ".")]
    if (not extra or Counter(result["ids"]) != Counter(baseline["ids"] + extra)
            or result["skipped"] != baseline["skipped"]):
        raise ValueError("Checks require active extra tests and unchanged original tests")
    return result


def recover(files, changes, baseline, routed, probe, attempts, remaining):
    """Challenge the visible choice and try distinct alternatives, smallest first."""
    selected = routed["selected"]
    groups = [selected] if selected is not None else []
    for count in range(1, len(changes) + 1):
        groups.extend(combinations(changes, count))
    rejected = {trial["files"] for trial in routed["attempts"] if not trial["passed"]}
    log = []
    answer = None
    stop = "no alternatives"
    for group in dict.fromkeys(groups):
        if group in rejected:
            continue
        if len(log) >= attempts:
            stop = "attempt limit"
            break
        staged = {**files, **{path: changes[path] for path in group}}
        result = timed("challenge", grade, staged, baseline, probe, remaining(), PROBE)
        log.append(dict(files=group, passed=result["passed"], failures=result["failures"]))
        if result["passed"]:
            answer = group
            stop = "challenge passed"
            break
    return dict(route="challenge", attempts=log, selected=answer, stop=stop,
                recovered=answer is not None and answer != selected)


def evaluate(name, files, edits, holdout, timeout=30, *, probe=None, attempts=4, deadline=180):
    if not 1 <= attempts <= 16 or not 1 <= deadline <= 1800:
        raise ValueError("Use 1 to 16 challenge attempts and a deadline of 1 to 1800 seconds")
    started = monotonic()

    def remaining():
        seconds = deadline - (monotonic() - started)
        if seconds <= 0:
            raise ValueError("Project deadline reached")
        return min(timeout, seconds)

    issues = discovery_issues(files)
    if issues:
        raise ValueError(issues[0])
    if any(Path(path).stem.casefold() in (GRADER, PROBE) for path in files):
        raise ValueError("Reserved test module already exists")
    if probe is not None and probe.strip() == holdout.strip():
        raise ValueError("Challenge and holdout tests must be distinct")
    if not 1 <= len(edits) <= 4 or len({item[0] for item in edits}) != len(edits):
        raise ValueError("Supply one to four edits in distinct files")
    changes = {item[0]: edit(GOAL, files, item) for item in edits}
    paths = tuple(changes)
    baseline = timed("baseline", run_tests, GOAL, files, remaining())
    strategy, reason = timed("routing", repair_plan, len(baseline["failures"]), len(paths))

    # All policies see the same result for the same snapshot. Count logical
    # trials per policy even when the physical subprocess can be shared.
    trials = {}
    rows = {}
    for policy in (*STRATEGIES, "routed"):
        route = strategy if policy == "routed" else policy
        if baseline["passed"]:
            route = "keep"
        history = []
        selected = () if route == "keep" else None
        for group in candidates(route, paths):
            if group not in trials:
                staged = {**files, **{path: changes[path] for path in group}}
                result = timed("trial", run_tests, GOAL, staged, remaining())
                trials[group] = dict(files=group, passed=verify(GOAL, baseline, result),
                                     failures=result["failures"])
            history.append(trials[group])
            if trials[group]["passed"]:
                selected = group
                break
        rows[policy] = dict(route=route, attempts=history, selected=selected)

    checks = 0
    if probe is not None:
        rows["adaptive"] = recover(files, changes, baseline, rows["routed"], probe, attempts, remaining)
        checks = len(rows["adaptive"]["attempts"])

    # Freeze every choice before the first grading run. No retries after grading.
    grades = {}
    for row in rows.values():
        selected = row["selected"]
        if selected is None:
            row.update(status="blocked", grade=None)
            continue
        if selected not in grades:
            staged = {**files, **{path: changes[path] for path in selected}}
            grades[selected] = timed("grading", grade, staged, baseline, holdout, remaining())
        result = grades[selected]
        row.update(status="verified" if result["passed"] else "missed", grade=result)
    return dict(case=name, baseline=baseline, proposed=paths, reason=reason, results=rows,
                suite_runs=1 + len(trials) + checks + len(grades),
                elapsed_ms=round((monotonic() - started) * 1000, 2))


def report(cases):
    summary = {}
    for policy in cases[0]["results"]:
        rows = [item["results"][policy] for item in cases]
        summary[policy] = dict(
            verified=sum(row["status"] == "verified" for row in rows),
            missed=sum(row["status"] == "missed" for row in rows),
            blocked=sum(row["status"] == "blocked" for row in rows),
            trials=sum(len(row["attempts"]) for row in rows),
            files=sum(len(row["selected"] or ()) for row in rows))
    return dict(cases=cases, summary=summary, suite_runs=sum(item["suite_runs"] for item in cases),
                elapsed_ms=sum(item["elapsed_ms"] for item in cases))


def local(args):
    root = args.project.absolute()
    holdout = args.holdout.resolve(strict=True)
    if holdout.is_relative_to(root.resolve()) or not holdout.is_file() or holdout.suffix != ".py":
        raise ValueError("Choose a Python holdout file outside the project")
    if holdout.stat().st_size > LIMIT:
        raise ValueError("Holdout exceeds the file size limit")
    probe = None
    if args.challenge:
        path = args.challenge.resolve(strict=True)
        if (path.is_relative_to(root.resolve()) or not path.is_file() or path.suffix != ".py"
                or path.stat().st_size > LIMIT or path.samefile(holdout)):
            raise ValueError("Use a separate challenge file outside the project")
        probe = path.read_bytes()
    files = snapshot(root)
    result = evaluate("local", files, args.edit, holdout.read_bytes(), args.timeout,
                      probe=probe, attempts=args.attempts, deadline=args.deadline)
    if snapshot(root) != files:
        raise ValueError("Project changed during evaluation")
    return result


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--case", choices=CASES, help="Run just one built-in project")
    parser.add_argument("--project", type=Path, help="Evaluate a trusted Python project")
    parser.add_argument("--edit", nargs=3, action="append", metavar=("FILE", "OLD", "NEW"))
    parser.add_argument("--holdout", type=Path, help="Separate unittest file outside the project")
    parser.add_argument("--adaptive", action="store_true", help="Challenge built-in repairs before grading")
    parser.add_argument("--challenge", type=Path, help="Trusted local regression tests for recovery")
    parser.add_argument("--attempts", type=int, default=4, help="Challenge suites per project (1-16)")
    parser.add_argument("--deadline", type=int, default=180, help="Seconds per project (1-1800)")
    parser.add_argument("--run", action="store_true", help="Allow execution of trusted local code and tests")
    parser.add_argument("--timeout", type=int, default=30, help="Seconds per suite (1 to 300)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 300:
        parser.error("Use a timeout of 1 to 300 seconds")
    custom = (args.project, args.edit, args.holdout, args.run)
    if (any(custom) or args.challenge) and (not all(custom) or args.case or args.adaptive):
        parser.error("Local projects require --project, --edit, --holdout and --run without --case")
    try:
        names = [args.case] if args.case else CASES
        data = report([local(args)] if args.project else
                      [evaluate(name, *case(name), args.timeout,
                                probe=challenge(name) if args.adaptive else None,
                                attempts=args.attempts, deadline=args.deadline) for name in names])
    except (OSError, ValueError, SyntaxError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(data, indent=2))
        return
    for item in data["cases"]:
        row = item["results"]["routed"]
        print(f"{item['case']} -> {row['route']} ({row['status']}). {item['reason']}")
        if "adaptive" in item["results"]:
            repair = item["results"]["adaptive"]
            print(f"  Challenge: {repair['status']} | {repair['stop']} | recovered={repair['recovered']}")
    print("\nStrategy    Verified  Missed  Blocked  Trials  Files")
    for policy, counts in data["summary"].items():
        print(f"{policy:10} {counts['verified']:9} {counts['missed']:7} {counts['blocked']:8}"
              f" {counts['trials']:7} {counts['files']:6}")
    print(f"Total suite runs with shared results: {data['suite_runs']}")
