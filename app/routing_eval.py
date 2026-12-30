"""Fit on keys F/G/H and compare routing to fixed strategies on P/V."""
import argparse
from collections import Counter
import json

from .benchmark import STRATEGIES, run_case
from .benchmark_cases import CASES
from .routing import LOCAL_PROFILE, category, hint_plan, run_hint


def fit(cases):
    profile = {}
    for case in cases:
        group = category(case.task, case.draft)
        row = profile.setdefault(group, dict(cases=0, wins=dict.fromkeys(STRATEGIES, 0)))
        row["cases"] += 1
        for outcome in run_case(case):
            row["wins"][outcome.strategy] += int(outcome.success)
    return profile


def evaluate(cases, profile):
    totals = {s: dict(success=0, steps=0) for s in (*STRATEGIES, "profile", "routed")}
    choices = Counter()
    for case in cases:
        plan = hint_plan(case.task, case.draft, profile=profile)
        choices[plan["strategy"]] += 1
        routes = {"profile": plan["profile_strategy"], "routed": plan["strategy"]}
        outcomes = {s: run_hint(case.task, case.draft, s) for s in STRATEGIES}
        for name, row in totals.items():
            outcome = outcomes[routes.get(name, name)]
            row["success"] += int(outcome["delivered"] and case.grade(outcome["answer"]))
            row["steps"] += outcome["steps"]
    return dict(results=totals, choices=dict(choices))


TRAIN = tuple(c for c in CASES if c.task.key in ("F", "G", "H"))
TEST = tuple(c for c in CASES if c.task.key in ("P", "V"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Rewrite the local training profile")
    args = parser.parse_args()
    profile = fit(TRAIN)
    if args.refresh:
        LOCAL_PROFILE.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_PROFILE.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evaluate(TEST, profile), indent=2))
