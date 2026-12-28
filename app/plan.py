"""Turn one request into a dependency-ordered plan. Preview is the default."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
import sqlite3
import sys

from . import route
from .recovery import Replanner, offline as local_choice, recover
from .agent import Agent
from .models import load_key, valid_text
from .task_plan import Planner, offline, validate
from .usage import ModelError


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
    if "recovery" in plan:
        report = plan["recovery"]
        if "environment" in report:
            env = report["environment"]
            change = ", ".join(env["changed"]) or ("first run" if env["first"] else "unchanged")
            history = "matching history available" if env["known"] else "no matching history"
            print(f"Environment: {change} | {history}")
        print("Reused:", ", ".join(report["resumed"]) or "none")
        for event in report["attempts"]:
            outcome = "passed" if event["exit_code"] == 0 else "failed"
            print(f"  {event['step']} | {event['strategy']} | {outcome}", *event["failures"])
            if "runtime" in event:
                sample = event["runtime"]
                print(f"    {sample['elapsed_ms']:.2f} ms | expected {sample['expected'] or 'unknown'}"
                      f" | observed {sample['actual']}")
                if sample["changed"]:
                    print("    Switched history after change in", ", ".join(sample["changed"]))
                if sample["withheld"]:
                    print("    Skipped learning from a retry spanning two environments.")
                if sample["unexpected"]:
                    print("    Unexpected result.", sample["diagnosis"])
        for change in report["decisions"]:
            if "learning" in change:
                learning = change["learning"]
                print(f"  History ({learning['profile']})")
                for step, stats in learning["candidates"].items():
                    print(f"    {step} | {stats['strategy']} | "
                          f"{stats['passed']}/{stats['trials']} passed | rank {stats['rank']:.2f}")
                    if "related" in stats:
                        match = stats["related"]
                        print(f"      Related: {match['passed']}/{match['trials']} passed | "
                              f"{match['similarity']:.0%} overlap | shared: {', '.join(match['shared'])}")
                    if "trust" in stats:
                        trust = stats["trust"]
                        print(f"      Trust: {trust['verdict']} | {trust['reason']}")
            print(f"  {change['step']} -> {change['strategy']} | {change['reason']}")
            for task in change.get("revised", []):
                needs = ", ".join(task["requires"]) or "nothing"
                print(f"    {task['step']} | {task['strategy']} | waits for {needs}")
        if report["blocked"]:
            print("Blocked:", ", ".join(report["blocked"]))
    print(f"Plan: {plan['status']}")


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("request")
    parser.add_argument("--provider", choices=("offline", "openai"), default="offline",
                        help="OpenAI sends the request for one paid planning call.")
    parser.add_argument("--max-steps", type=int, choices=range(1, 7), default=4)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--static-only", action="store_true", help="Block API tests and code trials")
    parser.add_argument("--run", action="store_true", help="Run supported offline demos only")
    parser.add_argument("--replan", choices=("offline", "openai"),
                        help="Recover failed demo tasks. OpenAI sends a paid failure summary.")
    parser.add_argument("--max-replans", type=int, choices=range(4), default=1)
    parser.add_argument("--checkpoint", help="Save progress or resume the same plan by name")
    parser.add_argument("--learn", metavar="PROFILE",
                        help="Rank recoveries from local history and reuse proven choices")
    policy = parser.add_mutually_exclusive_group()
    policy.add_argument("--transfer", action="store_true",
                        help="Use related portfolio outcomes to rank recovery attempts")
    policy.add_argument("--confidence", action="store_true",
                        help="Require consistent evidence before ranking or reusing repairs")
    policy.add_argument("--environment", action="store_true",
                        help="Apply confidence rules only to lessons from matching local conditions")
    policy.add_argument("--monitor", action="store_true",
                        help="Check conditions and compare predictions after every attempt")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    client = None
    try:
        if args.replan and not args.run:
            raise ValueError("--replan requires --run")
        if args.checkpoint is not None and not args.replan:
            raise ValueError("--checkpoint requires --replan")
        if args.learn is not None and not args.replan:
            raise ValueError("--learn requires --replan")
        if args.transfer and not args.learn:
            raise ValueError("--transfer requires --learn")
        if args.confidence and not args.learn:
            raise ValueError("--confidence requires --learn")
        if args.environment and not args.learn:
            raise ValueError("--environment requires --learn")
        if args.monitor and not args.learn:
            raise ValueError("--monitor requires --learn")
        if args.checkpoint is not None and args.provider != "offline":
            raise ValueError("Named checkpoints need the reproducible offline initial plan")
        if not valid_text(args.request, 500):
            raise ValueError("Use a single-line request of 1 to 500 printable characters")
        if args.provider == "openai":
            client = Planner(load_key())
        agent = Agent("Task planner", client.propose if client else offline)
        proposal = agent.run(args.request, args.max_steps)
        plan = validate(proposal, args.max_steps, workers=args.workers, static_only=args.static_only)
        plan["provider"] = args.provider
        status = int(plan["status"] == "needs clarification")
        if args.replan and plan["status"] == "ready":
            def choose(goal, evidence):
                nonlocal client
                if args.replan == "offline":
                    return local_choice(goal, evidence)
                if not isinstance(client, Replanner):
                    client = Replanner(load_key(), meter=client.meter if client else None)
                return client.choose(goal, evidence)

            report = recover(plan, choose, workers=args.workers, budget=args.max_replans,
                             checkpoint=args.checkpoint, learn=args.learn, transfer=args.transfer,
                             confidence=args.confidence, adaptive=args.environment, monitor=args.monitor)
            plan["recovery"] = report
            plan["status"] = report["status"]
            status = int(report["status"] != "completed")
        elif args.run:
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
