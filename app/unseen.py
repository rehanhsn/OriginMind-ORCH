"""Compare offline review routes on new goals, with and without familiar wording."""
import argparse
from collections import Counter
import json

from .benchmark import STRATEGIES
from .metrics import timed
from .routing import CEILING, StepLimit, hint_plan, run_hint
from .routing_eval import TRAIN, fit
from .unseen_cases import CASES, MEANING, PAIRS


def trial(case, profile, max_steps, *, templates=False):
    # Choose first. A normal run stops here if the chosen route exceeds the limit.
    try:
        plan = timed("routing", hint_plan, case.task, case.draft, profile=profile,
                     max_steps=max_steps, templates=templates)
    except StepLimit as exc:
        plan = exc.plan

    # Only the evaluator can see the other outcomes or grade any answer.
    outcomes = {}
    for strategy, ceiling in CEILING.items():
        if ceiling > max_steps:
            outcomes[strategy] = dict(status="blocked", steps=0, answer=None, trace=[])
            continue
        result = timed(strategy, run_hint, case.task, case.draft, strategy)
        answer = result["answer"] if result["delivered"] else None
        status = "withheld"
        if answer is not None:
            status = "correct" if case.grade(answer) else "wrong"
        outcomes[strategy] = dict(status=status, steps=result["steps"], answer=answer,
                                  trace=result["trace"])

    routed = outcomes[plan["strategy"]]
    baseline = outcomes[plan["profile_strategy"]]
    successful = {s: r["steps"] for s, r in outcomes.items() if r["status"] == "correct"}
    fewest = min(successful.values(), default=None)
    return dict(name=case.name, goal=case.task.goal, draft=case.draft,
                wording="familiar" if case.name.endswith("-control") else "new",
                plan=plan, outcomes=outcomes, routed=routed, profile=baseline,
                cheapest=[s for s, steps in successful.items() if steps == fewest],
                profile_extra_steps=baseline["steps"] - fewest if baseline["status"] == "correct" else None,
                extra_steps=routed["steps"] - fewest if routed["status"] == "correct" else None)


def summarize(rows):
    totals = {}
    for strategy in (*STRATEGIES, "profile", "routed"):
        results = [r["outcomes"][strategy] if strategy in STRATEGIES else r[strategy] for r in rows]
        counts = Counter(r["status"] for r in results)
        totals[strategy] = dict(correct=counts["correct"], wrong=counts["wrong"],
                                blocked=counts["blocked"], withheld=counts["withheld"],
                                steps=sum(r["steps"] for r in results))
    return totals


def wording_counts(rows, route):
    """Use the worker's independent grade to distinguish fixes from needless edits."""
    valid = [r for r in rows if r["outcomes"]["A"]["status"] == "correct"]
    return dict(valid=len(valid),
                preserved=sum(r[route]["answer"] == r["draft"] for r in valid),
                unnecessary_rewrites=sum("rewrite" in r[route]["trace"] for r in valid),
                blocked=sum(r[route]["status"] == "blocked" for r in valid),
                invalid_preserved=sum(r[route]["answer"] == r["draft"] for r in rows
                                      if r["outcomes"]["A"]["status"] == "wrong"))


def evaluate(case_name=None, max_steps=5, *, pairs=False, meaning=False, templates=False):
    cases = MEANING if meaning else PAIRS if pairs else CASES
    if case_name is not None:
        cases = [c for c in CASES + PAIRS + MEANING if c.name == case_name]
    if not cases:
        raise ValueError("Unknown routing case")
    # Always use the same training rows, even in a checkout with a custom profile.
    profile = fit(TRAIN)
    rows = [trial(case, profile, max_steps, templates=templates) for case in cases]
    splits = {}
    for wording in ("new", "familiar"):
        subset = [r for r in rows if r["wording"] == wording]
        if subset:
            splits[wording] = dict(drafts=len(subset), summary=summarize(subset))
    return dict(mode="offline", api_calls=0, training_cases=len(TRAIN), max_steps=max_steps,
                recognition="templates" if templates else "meaning",
                goals=len({r["goal"] for r in rows}), drafts=len(rows), summary=summarize(rows),
                splits=splits, choices=dict(Counter(r["plan"]["strategy"] for r in rows)),
                wording={route: wording_counts(rows, route) for route in ("profile", "routed")},
                extra_steps=sum(r["extra_steps"] for r in rows if r["extra_steps"] is not None),
                cases=rows)


def display(report):
    print(f"Offline | recognition: {report['recognition']} | training drafts: {report['training_cases']} | "
          f"new goals: {report['goals']} | "
          f"test drafts: {report['drafts']} | step limit: {report['max_steps']}")
    if len(report["cases"]) == 1:
        row = report["cases"][0]
        plan = row["plan"]
        print(f"{row['goal']}\nDraft: {row['draft']}")
        print(f"Profile signal: {plan['signal']}")
        print(f"Training group: {plan['group']}")
        for key, option in plan["alternatives"].items():
            print(f"  {key} {option['name']:<16} {option['successes']}/{plan['training_cases']} "
                  f"correct, step limit {option['max_steps']}")
        if plan["wording_match"]:
            print(f"Profile alone: {plan['profile_strategy']}. Selected A. {plan['reason']}")
        else:
            print(f"Selected {plan['strategy']} ({plan['label']}) by successes, then step limit, then A-D.")
        print("Route:", " -> ".join(row["routed"]["trace"]) or "blocked before execution")
        print("Result:", row["routed"]["answer"] or row["routed"]["status"])
        print("Cheapest correct strategy in hindsight:", ", ".join(row["cheapest"]) or "none")
    print(f"{'Strategy':<21} {'Correct':>8} {'Wrong':>6} {'Blocked':>8} {'Withheld':>9} {'Steps':>6}")
    for name, result in report["summary"].items():
        label = f"{name} {STRATEGIES[name]}" if name in STRATEGIES else name.capitalize()
        print(f"{label:<21} {result['correct']:>8} {result['wrong']:>6} "
              f"{result['blocked']:>8} {result['withheld']:>9} {result['steps']:>6}")
    if len(report["cases"]) > 1:
        for name, counts in report["wording"].items():
            print(f"{name.capitalize()}: kept {counts['preserved']}/{counts['valid']} valid drafts, "
                  f"rewrote {counts['unnecessary_rewrites']}, blocked {counts['blocked']}, "
                  f"kept {counts['invalid_preserved']} invalid drafts")
    for wording, split in report["splits"].items():
        routed = split["summary"]["routed"]
        print(f"Routed ({wording} wording): {routed['correct']}/{split['drafts']} correct, "
              f"steps: {routed['steps']}")
    print("Planned:", ", ".join(f"{s}={report['choices'].get(s, 0)}" for s in STRATEGIES))
    print(f"Extra steps on correct routes vs. hindsight: {report['extra_steps']}")


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    subset = parser.add_mutually_exclusive_group()
    subset.add_argument("--case", choices=[c.name for c in CASES + PAIRS + MEANING], help="Explain one decision")
    subset.add_argument("--pairs", action="store_true", help="Compare valid hints with near misses")
    subset.add_argument("--meaning", action="store_true", help="Compare equivalent actions with near misses")
    parser.add_argument("--templates", action="store_true", help="Replay v0.4.0 wording rules for routing")
    parser.add_argument("--max-steps", type=int, choices=range(1, 6), default=5,
                        help="Block routes whose worst case exceeds this limit")
    parser.add_argument("--json", action="store_true", help="Include every choice and outcome")
    args = parser.parse_args(argv)
    report = evaluate(args.case, args.max_steps, pairs=args.pairs,
                      meaning=args.meaning, templates=args.templates)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)


if __name__ == "__main__":
    main()
