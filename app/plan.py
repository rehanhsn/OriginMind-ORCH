"""Turn one request into a dependency-ordered plan. Preview is the default."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
import sqlite3
import sys

from app import route
from app.agent import Agent
from app.models import load_key, valid_text
from app.task_plan import Planner, offline, validate
from app.usage import ModelError


def run_local(plan, workers, static_only):
    """Run sequentially and stop at the first unsuccessful prerequisite."""
    if plan["status"] != "ready" or not plan["steps"]:
        return 1
    status = 0
    outputs = {}
    for step in plan["steps"]:
        args = ["--workers", str(workers)]
        if static_only:
            args.append("--static-only")
        output = StringIO()
        with redirect_stdout(output):
            status = route.main([*args, "--", step["action"]])
        outputs[step["id"]] = dict(exit_code=status, output=output.getvalue().strip())
        if status:
            break
    plan["results"] = outputs
    plan["status"] = "stopped" if status else "completed"
    return status


def show(plan):
    print(f"Objective: {plan['objective']}")
    for constraint in plan["constraints"]:
        print(f"Constraint: {constraint}")
    if plan["question"]:
        print(plan["question"])
    tasks = {step["id"]: step for step in plan["steps"]}
    for index, stage in enumerate(plan["stages"], 1):
        print(f"Stage {index}")
        for name in stage:
            row = tasks[name]
            strategy = row["route"]["strategy"] if row["route"] else "manual"
            after = ", ".join(row["depends_on"]) or "none"
            print(f"  {name} | {row['role']} | {strategy} | prerequisites: {after}")
            print(f"    Task: {row['task']}")
            print(f"    Check: {row['check']}")
            print(f"    Action: {row['action']}")
            if name in plan.get("results", {}):
                print(plan["results"][name]["output"])
    print(f"Plan: {plan['status']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request")
    parser.add_argument("--provider", choices=("offline", "openai"), default="offline",
                        help="OpenAI sends the request for one paid planning call.")
    parser.add_argument("--max-steps", type=int, choices=range(1, 7), default=4)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--static-only", action="store_true", help="Block API tests and code trials")
    parser.add_argument("--run", action="store_true", help="Run supported offline demos only")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    client = None
    try:
        if not valid_text(args.request, 500):
            raise ValueError("Use a single-line request of 1 to 500 printable characters")
        if args.provider == "openai":
            client = Planner(load_key())
        agent = Agent("Task planner", client.propose if client else offline)
        proposal = agent.run(args.request, args.max_steps)
        plan = validate(proposal, args.max_steps, workers=args.workers, static_only=args.static_only)
        plan["provider"] = args.provider
        status = int(plan["status"] == "needs clarification")
        if args.run:
            status = run_local(plan, args.workers, args.static_only)
        if args.json:
            print(json.dumps(plan, indent=2))
        else:
            show(plan)
        return status
    except ValueError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    except (ModelError, sqlite3.Error, OSError) as exc:
        reason = str(exc) if isinstance(exc, ModelError) else "Local storage unavailable."
        print(f"Stopped: {reason}", file=sys.stderr)
        return 3
    finally:
        if client:
            print(client.meter.summary(), file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
