"""Choose an offline workflow for a hint, portfolio brief or user-service demo."""
import argparse
import json
import sqlite3
import sys

from . import delegate, integrate
from .metrics import timed
from .routing import StepLimit, hint_plan, run_hint, workflow
from .team import Task
from .workspace import AUDIENCES, Workspace


def choose(args):
    if args.draft is not None:
        if (args.goal is not None or args.project is not None or args.spec
                or args.max_calls or args.workers or args.audience):
            raise ValueError("Use --draft separately from project workflows")
        task = Task(args.key, args.action, args.max_chars, max_revisions=1)
        plan = hint_plan(task, args.draft, max_steps=args.max_steps or 5,
                         min_confidence=args.min_confidence)
        return plan, task
    if args.min_confidence is not None:
        raise ValueError("Adaptive verification requires --draft")
    if not args.goal or args.max_steps or (args.key, args.action, args.max_chars) != ("J", "jump", 44):
        raise ValueError("Supply a goal or use --draft with the hint options")
    prior = None
    version, audience = 0, "general"
    if args.project is not None:
        version, audience, prior = Workspace(args.project, inspect_only=True).read()
    if args.audience and not args.project:
        raise ValueError("--audience needs a named portfolio project")
    if args.audience and audience != args.audience and prior and prior.get("kind") != "interface":
        prior = None
    plan = workflow(args.goal, workers=args.workers or 2, max_calls=args.max_calls or 12,
                    prior=prior, static_only=args.static_only)
    if plan["domain"] == "portfolio" and args.spec:
        raise ValueError("--spec applies only to the user service")
    if plan["domain"] != "portfolio" and (args.max_calls or args.audience):
        raise ValueError("--max-calls and --audience apply only to portfolio delegation")
    if args.project:
        plan.update(project=args.project, version=version)
    return plan, prior["tree"]["answer"] if plan["strategy"] == "reuse" else None


def dispatch(args, plan, context):
    if plan["domain"] == "hint":
        result = run_hint(context, args.draft, plan["strategy"])
        if args.trace:
            print(json.dumps(dict(plan=plan, result=result), indent=2))
        else:
            print(f"Steps used: {result['steps']}")
            print(result["answer"] if result["delivered"] else "Delivery blocked")
        return 0 if result["delivered"] else 1
    if plan["strategy"] == "reuse":
        print(context)
        return 0
    options = ["--workers", str(plan["workers"])]
    if args.project is not None:
        options.append(f"--project={args.project}")
    if plan["domain"] == "portfolio":
        if args.audience:
            options.extend(["--audience", args.audience])
        goal = " ".join(args.goal.split())
        return delegate.main([*options, "--max-calls", str(plan["max_calls"]), "--", goal])
    if args.spec:
        options.append(f"--spec={args.spec}")
    if plan["strategy"] == "code repair" and not plan["replay"]:
        options.extend(["--repair-code", "offline"])
    elif plan["strategy"] != "contract":
        options.append("--execute")
    return integrate.main(options, static_only=args.static_only)


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("goal", nargs="?", help="For example 'Test API' or 'Plan introduction and contact'")
    parser.add_argument("--draft", help="Route a control hint through one review strategy")
    parser.add_argument("--key", default="J")
    parser.add_argument("--action", default="jump")
    parser.add_argument("--max-chars", type=int, default=44)
    parser.add_argument("--max-steps", type=int, choices=range(1, 6), help="Hint work budget")
    policy = parser.add_mutually_exclusive_group()
    policy.add_argument("--adaptive", dest="min_confidence", action="store_const", const=0.8,
                        help="Require extra review below 80 percent confidence in a hint")
    policy.add_argument("--min-confidence", type=float, help="Adaptive threshold from 0 to 1")
    parser.add_argument("--workers", type=int, choices=(1, 2, 3))
    parser.add_argument("--max-calls", type=int, help="Portfolio call budget (1-64)")
    parser.add_argument("--project")
    parser.add_argument("--audience", choices=AUDIENCES)
    parser.add_argument("--spec", help="User API contract in JSON")
    parser.add_argument("--static-only", action="store_true", help="Block local service or code trials")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--plan", action="store_true", help="Print the decision as JSON and stop")
    output.add_argument("--trace", action="store_true",
                        help="Run one --draft route and print its decision and steps as JSON")
    args = parser.parse_args(argv)
    try:
        if args.trace and args.draft is None:
            raise ValueError("--trace requires a hint supplied with --draft")
        if args.max_calls is not None and not 1 <= args.max_calls <= 64:
            raise ValueError("Call budget must be 1-64")
        plan, context = timed("routing", choose, args)
        if args.plan:
            print(json.dumps(plan, indent=2))
            return 0
        if not args.trace:
            print(f"Selected {plan.get('label', plan['strategy'])} | {plan['reason']}", flush=True)
        return timed("execution", dispatch, args, plan, context)
    except StepLimit as exc:
        if args.trace:
            print(json.dumps(dict(plan=exc.plan, result=None, blocked=str(exc)), indent=2))
        else:
            print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error):
        print("Routing profile or project storage unavailable.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
