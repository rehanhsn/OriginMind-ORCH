"""Measure selective review on labelled drafts without sending model requests."""
import argparse
import json
from time import perf_counter

from .confidence import score
from .project_cases import CASES as PROJECTS, case as project, challenge
from .project_routing import evaluate, report
from .routing import StepLimit, hint_plan, run_hint
from .routing_eval import TRAIN, fit
from .unseen_cases import CASES, MEANING, PAIRS


def compare(cases, threshold=0.8, max_steps=5):
    profile = fit(TRAIN)
    policies = {"templates": dict(templates=True), "meaning": {},
                "adaptive": dict(min_confidence=threshold)}
    observations, summary, rows = [], {}, []
    for name, options in policies.items():
        start = perf_counter()
        total = dict(correct=0, wrong=0, withheld=0, blocked=0, kept_valid=0,
                     kept_invalid=0, unnecessary_rewrites=0, checks=0, steps=0)
        for case in cases:
            try:
                plan = hint_plan(case.task, case.draft, profile=profile,
                                 max_steps=max_steps, **options)
            except StepLimit as exc:
                plan = exc.plan
                status = "blocked"
                result = None
            else:
                result = run_hint(case.task, case.draft, plan["strategy"])
                total["steps"] += result["steps"]
                total["checks"] += int(plan["uses_verifier"])
                total["unnecessary_rewrites"] += int(case.correct and "rewrite" in result["trace"])
                status = "withheld"
                if result["delivered"]:
                    status = "correct" if case.grade(result["answer"]) else "wrong"
                    if case.draft == result["answer"]:
                        total["kept_valid" if case.correct else "kept_invalid"] += 1
            if name == "adaptive":
                observations.append((plan["confidence"], case.correct))
            total[status] += 1
            rows.append(dict(case=case.name, policy=name, expected_valid=case.correct,
                             strategy=plan["strategy"], status=status, result=result,
                             confidence=plan.get("confidence")))
        summary[name] = dict(**total, elapsed_ms=round((perf_counter() - start) * 1000, 3))
    return dict(drafts=len(cases), threshold=threshold, max_steps=max_steps,
                api_calls=0, tokens=0, estimated_usd=0, calibration=score(observations),
                summary=summary, rows=rows)


def assess(*, threshold=0.8, max_steps=5, projects=False):
    """Return the same evidence for both Python callers and the command line."""
    data = compare(CASES + PAIRS + MEANING, threshold, max_steps)
    passed = data["summary"]["adaptive"]["correct"] == data["drafts"]
    if projects:
        checks = report([evaluate(name, *project(name), probe=challenge(name)) for name in PROJECTS])
        data["projects"] = checks
        passed &= checks["summary"]["adaptive"]["verified"] == len(PROJECTS)
    data["passed"] = passed
    return data


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, allow_abbrev=False)
    parser.add_argument("--min-confidence", type=float, default=0.8)
    parser.add_argument("--max-steps", type=int, choices=range(1, 6), default=5)
    parser.add_argument("--projects", action="store_true", help="Also run six built-in Python projects")
    parser.add_argument("--check", action="store_true", help="Exit 1 for any unresolved adaptive case")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not 0 <= args.min_confidence <= 1:
        parser.error("Use a threshold from 0 to 1")
    data = assess(threshold=args.min_confidence, max_steps=args.max_steps, projects=args.projects)
    passed = data["passed"]
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(f"Offline | {data['drafts']} drafts | threshold {args.min_confidence:.0%} | 0 API calls")
        print("Policy       Correct   Wrong  Blocked  Withheld  Rewrites*  Checks  Steps       ms")
        for name, t in data["summary"].items():
            print(f"{name:12} {t['correct']:7} {t['wrong']:7} {t['blocked']:8} {t['withheld']:9}"
                  f" {t['unnecessary_rewrites']:10} {t['checks']:7} {t['steps']:6} {t['elapsed_ms']:8.2f}")
        print("* Rewrites of already correct drafts.")
        stats = data["calibration"]
        print(f"Brier score {stats['brier']:.4f} | calibration error {stats['calibration_error']:.4f}")
        if args.projects:
            for name in ("routed", "adaptive"):
                print(f"{name}: {data['projects']['summary'][name]['verified']}/{len(PROJECTS)} projects verified")
        print("All adaptive cases passed." if passed else "Unresolved adaptive cases. See --json.")
    return int(args.check and not passed)
