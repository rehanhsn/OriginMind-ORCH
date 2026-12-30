"""Compare four hint workflows. Offline by default. See docs/benchmarks.md."""
import argparse
from dataclasses import asdict, dataclass, replace
import json
from math import ceil
import re
import sqlite3
from statistics import median
import sys
from time import perf_counter_ns

from .benchmark_cases import CASES
from .critic import review_hint, verify_hint
from .models import MODEL, OpenAIRoles, load_key
from .team import offline_revision
from .usage import ModelError, USD


STRATEGIES = {"A": "Worker", "B": "Self-review", "C": "Critic", "D": "Critic + checks"}
LIVE_CASE = "too-long-F"
OFFLINE_REPEATS = 5


@dataclass(frozen=True)
class Work:
    ns: int = 0
    calls: int = 0
    inputs: int = 0
    outputs: int = 0
    cost: int = 0  # Same integer billionths of USD as usage.Meter.

    def __add__(self, other):
        return Work(self.ns + other.ns, self.calls + other.calls, self.inputs + other.inputs,
                    self.outputs + other.outputs, self.cost + other.cost)


def measure(fn, meter=None):
    """Time actual work and attribute only this operation's meter increments."""
    if meter is not None:
        calls, inputs, outputs, cost = meter.requests, meter.inputs, meter.outputs, meter.cost
    start = perf_counter_ns()
    value = fn()
    elapsed = perf_counter_ns() - start
    if meter is None:
        return value, Work(elapsed)
    return value, Work(elapsed, meter.requests - calls, meter.inputs - inputs,
                       meter.outputs - outputs, meter.cost - cost)


def self_check(task, draft):
    """Scripted author checks literal requirements against its own text."""
    issues = []
    if not re.search(rf"\b{re.escape(task.key)}\b", draft):
        issues.append(f"Include {task.key}.")
    if not re.search(rf"\b{re.escape(task.action)}\b", draft, re.I):
        issues.append(f"Include {task.action}.")
    if len(draft) > task.max_chars:
        issues.append(f"Stay within {task.max_chars} characters.")
    return tuple(issues)


@dataclass(frozen=True)
class Result:
    case: str
    strategy: str
    first: str
    final: str
    initially_correct: bool
    correct: bool
    delivered: bool
    format_pass: bool
    feedback: tuple[str, ...]
    approved_bad_draft: bool
    work: Work

    @property
    def revised(self):
        return bool(self.feedback)

    @property
    def success(self):
        return self.delivered and self.correct


def run_case(case, roles=None):
    """One shared first draft, at most one review and one rewrite per strategy."""
    task = case.task
    meter = roles.meter if roles else None
    if roles:
        # One generation, two review requests and at most three rewrites.
        if meter.budget.requests - meter.requests < 6:
            raise ModelError("A live comparison needs capacity for six requests.")
        draft, generation = measure(lambda: roles.write(task.goal, "", ()), meter)
    else:
        # Replaying a fixture incurs no generation latency or API charges.
        draft, generation = case.draft, Work()
    return compare_draft(case, draft, roles, generation)


def compare_draft(case, draft, roles=None, generation=Work()):
    """Evaluate four strategies on the same text, optionally supplied by a router."""
    task = case.task
    meter = roles.meter if roles else None

    def author():
        if roles:
            return roles.self_review(task.goal, draft).feedback
        return self_check(task, draft)

    def independent():
        if roles:
            return roles.review(task.goal, draft).feedback
        return review_hint(task, draft).feedback

    own, own_work = measure(author, meter)
    external, external_work = measure(independent, meter)
    failures, check_work = measure(lambda: verify_hint(task, draft))
    # Share identical operations. Each row includes their full standalone cost.
    decisions = {
        "A": ((), generation),
        "B": (own, generation + own_work),
        "C": (external, generation + external_work),
        "D": (external + failures, generation + external_work + check_work),
    }
    trials = []
    rewrites = {}
    for strategy, (feedback, work) in decisions.items():
        final = draft
        if feedback:
            def rewrite():
                if roles:
                    return roles.write(task.goal, draft, feedback)
                return offline_revision(task, draft)

            if feedback not in rewrites:
                rewrites[feedback] = measure(rewrite, meter)
            final, revision = rewrites[feedback]
            work += revision

        # Only D can use verification to veto delivery. The evaluator computes
        # format compliance for the other arms after they have finished.
        delivered = True
        if strategy == "D":
            if feedback:
                failures, recheck = measure(lambda: verify_hint(task, final))
                work += recheck
            delivered = not failures
        trials.append((strategy, final, delivered, feedback, work))

    # Keep evaluation labels out of the entire proposal and review loop.
    results = []
    baseline = case.grade(draft)
    for strategy, final, delivered, feedback, work in trials:
        results.append(Result(case.name, strategy, draft, final, baseline, case.grade(final),
                              delivered, not verify_hint(task, final), feedback,
                              strategy != "A" and not feedback and not baseline, work))
    return results


def summarize(rows):
    """One group of strategy results. Failed deliveries remain in the denominator."""
    successes = sum(r.success for r in rows)
    spent = sum((r.work for r in rows), Work())
    times = sorted(r.work.ns / 1_000_000 for r in rows)
    return {
        "tasks": len(rows),
        "successes": successes,
        "accuracy": successes / len(rows),
        "format_passes": sum(r.format_pass for r in rows),
        "withheld": sum(not r.delivered for r in rows),
        "bad_deliveries": sum(r.delivered and not r.correct for r in rows),
        "false_approvals": (None if rows[0].strategy == "A"
                            else sum(r.approved_bad_draft for r in rows)),
        "revisions": sum(r.revised for r in rows),
        "unnecessary": sum(r.revised and r.initially_correct for r in rows),
        "fixed": sum(not r.initially_correct and r.success for r in rows),
        "regressions": sum(r.initially_correct and not r.success for r in rows),
        "median_ms": median(times),
        "p95_ms": times[ceil(len(rows) * 0.95) - 1],
        "api_calls": spent.calls,
        "input_tokens": spent.inputs,
        "output_tokens": spent.outputs,
        "estimated_usd": spent.cost / USD,
        "usd_per_success": spent.cost / USD / successes if successes else None,
    }


def replay(case):
    """Repeat deterministic operations for timing, counting the task only once."""
    trials = [run_case(case) for _ in range(OFFLINE_REPEATS)]
    for group in zip(*trials):
        row = group[0]
        ns = median(r.work.ns for r in group)
        yield replace(row, work=replace(row.work, ns=ns))


def benchmark(roles=None, case_name=None):
    if roles and case_name is None:
        case_name = LIVE_CASE
    cases = [c for c in CASES if c.name == case_name] if case_name else CASES
    if not cases:
        raise ValueError("Unknown case. Try extra-step-F or reversed-G.")
    results = []
    for case in cases:
        results.extend(run_case(case, roles) if roles else replay(case))
    summary = {key: summarize([r for r in results if r.strategy == key]) for key in STRATEGIES}
    return {
        "mode": "live" if roles else "offline replay",
        "model": MODEL if roles else None,
        "timing_repeats": 1 if roles else OFFLINE_REPEATS,
        "goals": {c.name: c.task.goal for c in cases},
        "summary": summary,
        "rows": [dict(asdict(r), success=r.success, revised=r.revised) for r in results],
    }


def display(report):
    print(f"Hint benchmark | {report['mode']} | one review and one rewrite at most")
    print("Strategy           Success    Format   Fixed  False OK  Rewrites  Unneeded  Regressions")
    for key, s in report["summary"].items():
        name = f"{key} {STRATEGIES[key]}"
        rate = f"{s['successes']}/{s['tasks']}"
        false_ok = "-" if s["false_approvals"] is None else str(s["false_approvals"])
        print(f"{name:18} {rate:>7} {s['format_passes']:9} {s['fixed']:7} {false_ok:>9} "
              f"{s['revisions']:9} {s['unnecessary']:9} {s['regressions']:12}")
    print("\nStandalone work (shared operations count in each row)")
    print("     Median ms     p95 ms    Calls    Input   Output   Est. USD     USD/success")
    for key, s in report["summary"].items():
        unit = s["usd_per_success"]
        cost = "-" if unit is None else f"{unit:.9f}"
        print(f"{key} {s['median_ms']:12.5f} {s['p95_ms']:10.5f} {s['api_calls']:8} "
              f"{s['input_tokens']:8} {s['output_tokens']:8} {s['estimated_usd']:12.9f} {cost:>14}")
    if len(report["goals"]) == 1:
        print(next(iter(report["goals"].values())))
        print("Shared first draft:", report["rows"][0]["first"])
        for row in report["rows"]:
            print(row["strategy"], row["final"] if row["delivered"] else "(withheld)")
            for note in row["feedback"]:
                print("  ", note)


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--live", action="store_true",
                        help="Generate one paired example with Luna (up to six paid requests)")
    parser.add_argument("--json", action="store_true", help="Print summary and per-task data as JSON")
    parser.add_argument("--case", help="Inspect one task, e.g. extra-step-F or reversed-G")
    args = parser.parse_args(argv)
    if args.case is not None and args.case not in {c.name for c in CASES}:
        parser.error("Unknown case. Try extra-step-F or reversed-G.")
    roles = None
    try:
        if args.live:
            roles = OpenAIRoles(load_key())
        report = benchmark(roles, args.case)
    except (OSError, sqlite3.Error, ModelError) as exc:
        print(str(exc) if isinstance(exc, ModelError) else "Local files unavailable.", file=sys.stderr)
        if roles:
            print(roles.meter.summary(), file=sys.stderr)
        return 3
    if roles:
        meter = roles.meter
        report["actual_usage"] = dict(api_calls=meter.requests, input_tokens=meter.inputs,
                                      output_tokens=meter.outputs, estimated_usd=meter.cost / USD)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)
        if roles:
            print("Actual shared run |", roles.meter.summary())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
