"""Choose an offline workflow for a hint, portfolio brief or user-service demo."""
import argparse
import json
import sqlite3
import sys

import delegate
import integrate
from routing import hint_plan, run_hint, workflow
from team import Task
from workspace import Workspace


def choose(args):
    if args.draft is not None:
        if args.goal or args.project is not None or args.spec or args.max_calls or args.workers:
            raise ValueError("Use --draft separately from project workflows")
        task = Task(args.key, args.action, args.max_chars, max_revisions=1)
        plan = hint_plan(task, args.draft, max_steps=args.max_steps or 5)
        return plan, task
    if not args.goal or args.max_steps or (args.key, args.action, args.max_chars) != ("J", "jump", 44):
        raise ValueError("Supply a goal or use --draft with the hint options")
    prior = None
    if args.project is not None:
        prior = Workspace(args.project, inspect_only=True).read()[2]
    plan = workflow(args.goal, workers=args.workers or 2, max_calls=args.max_calls or 12,
                    prior=prior, static_only=args.static_only)
    if "max_calls" in plan and args.spec:
        raise ValueError("--spec applies only to the user service")
    if "max_calls" not in plan and args.max_calls:
        raise ValueError("--max-calls applies only to portfolio delegation")
    return plan, None


def dispatch(args, plan, task):
    if task:
        result = run_hint(task, args.draft, plan["strategy"])
        print(f"Steps used: {result['steps']}")
        print(result["answer"] if result["delivered"] else "Delivery blocked")
        return 0 if result["delivered"] else 1
    options = ["--workers", str(plan["workers"])]
    if args.project is not None:
        options.append(f"--project={args.project}")
    if "max_calls" in plan:
        return delegate.main([*options, "--max-calls", str(plan["max_calls"]), "--", args.goal])
    if args.spec:
        options.append(f"--spec={args.spec}")
    if plan["strategy"] == "code repair" and not plan["replay"]:
        options.extend(["--repair-code", "offline"])
    elif plan["strategy"] != "contract":
        options.append("--execute")
    return integrate.main(options, static_only=args.static_only)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goal", nargs="?", help="For example 'Test API' or 'Plan introduction and contact'")
    parser.add_argument("--draft", help="Route a control hint through one Phase 5 strategy")
    parser.add_argument("--key", default="J")
    parser.add_argument("--action", default="jump")
    parser.add_argument("--max-chars", type=int, default=44)
    parser.add_argument("--max-steps", type=int, choices=range(1, 6), help="Hint work budget")
    parser.add_argument("--workers", type=int, choices=(1, 2, 3))
    parser.add_argument("--max-calls", type=int, help="Portfolio call budget (1-64)")
    parser.add_argument("--project")
    parser.add_argument("--spec", help="Phase 9 interface specification")
    parser.add_argument("--static-only", action="store_true", help="Block local service or code trials")
    parser.add_argument("--plan", action="store_true", help="Print the decision as JSON and stop")
    args = parser.parse_args(argv)
    try:
        if args.max_calls is not None and not 1 <= args.max_calls <= 64:
            raise ValueError("Call budget must be 1-64")
        plan, task = choose(args)
        if args.plan:
            print(json.dumps(plan, indent=2))
            return 0
        print(f"Selected {plan.get('label', plan['strategy'])} | {plan['reason']}", flush=True)
        return dispatch(args, plan, task)
    except ValueError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error):
        print("Routing profile or project storage unavailable.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
