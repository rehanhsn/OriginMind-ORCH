"""A game hint team. Offline by default. Run python team.py --help."""
import argparse
import json
import re
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from models import MODEL, OpenAIRoles, load_key
from orchestrator import Attempt, run_rounds
from planning import Limits, offline_planner, validate_plan
from registry import AgentFactory, Registry
from usage import ModelError


@dataclass(frozen=True)
class Task:
    key: str = "J"
    action: str = "jump"
    max_chars: int = 44
    max_revisions: int = 2

    def __post_init__(self):
        if not isinstance(self.key, str) or not re.fullmatch(r"[A-Za-z0-9]+", self.key):
            raise ValueError("Use a single key name like J or Space")
        if not isinstance(self.action, str) or not re.fullmatch(r"[a-z]+( [a-z]+)*", self.action):
            raise ValueError("Use lowercase words like jump or move left")
        for value, low, high in ((self.max_chars, 1, 500), (self.max_revisions, 0, 5)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"Expected an integer from {low} to {high}")

    @property
    def goal(self):
        return f"Explain how to {self.action} with {self.key} in at most {self.max_chars} character{'s' if self.max_chars != 1 else ''}."


Planner = Callable[[str, int], dict]


def execute(task: Task, *, provider: Planner = offline_planner, limits=Limits(), on_plan=None,
            roles=None):
    """Run a fresh team. The provider can propose data, never executable actions."""
    registry = Registry()

    def invoke(agent, *args):
        # Include the running coordinator and planner in the same shared cap.
        if sum(a.calls for a in registry) >= limits.max_calls:
            raise RuntimeError("Shared call budget exhausted")
        return agent.run(*args)

    def write(goal, previous, feedback):
        if not feedback:
            return f"Press {task.key}."
        full = f"Press {task.key} to {task.action}."
        return full if len(full) <= task.max_chars else f"{task.key}: {task.action}"

    def critique(goal, draft):
        if not re.search(rf"(?: to |: ){re.escape(task.action)}[.]?$", draft):
            return (f"Explain the action '{task.action}'.",)
        return ()

    def verify(goal, draft):
        errors = []
        if not re.match(rf"^(?:Press )?{re.escape(task.key)}(?:[.: ]|$)", draft):
            errors.append(f"Use key {task.key}.")
        if len(draft) > task.max_chars:
            errors.append("Shorten the hint.")
        if roles is not None and draft not in (
            f"Press {task.key} to {task.action}.", f"{task.key}: {task.action}"
        ):
            errors.append(f"Use 'Press {task.key} to {task.action}.' or '{task.key}: {task.action}'.")
        return tuple(errors)

    def coordinate(goal):
        planner = factory.create("Planner", parent_id=root.id)
        proposal = invoke(planner, goal, task.max_revisions)
        plan = validate_plan(proposal, max_revisions=task.max_revisions, limits=limits)
        if roles is not None and 2 * (1 + plan.max_revisions) > roles.meter.budget.requests:
            raise ModelError("Plan exceeds the live request limit. Reduce the revision count.")
        if on_plan is not None:
            on_plan(plan)

        # Reporting lines stay under local control regardless of execution order.
        writer = factory.create("Writer", parent_id=planner.id)
        agents = {
            "Writer": writer,
            "Critic": factory.create("Critic", parent_id=writer.id),
            "Verifier": factory.create("Verifier", parent_id=root.id),
        }

        def run_round(previous, feedback):
            results = {}
            for step in plan.steps:
                agent = agents[step.role]
                if step.role == "Writer":
                    results["Writer"] = invoke(agent, goal, previous, feedback)
                else:
                    # Each reviewer sees only the original goal and current draft.
                    results[step.role] = invoke(agent, goal, results["Writer"])
            return Attempt(results["Writer"], results["Critic"], results["Verifier"])

        return run_rounds(goal, run_round, plan.max_revisions)

    factory = AgentFactory(registry, {
        "Coordinator": coordinate, "Planner": provider,
        "Writer": roles.write if roles is not None else write,
        "Critic": roles.critique if roles is not None else critique, "Verifier": verify,
    })
    root = factory.create("Coordinator")
    return invoke(root, task.goal), registry


def show_plan(plan):
    print("Execution order:", " -> ".join(step.role for step in plan.steps))
    print(f"Revision limit: {plan.max_revisions} | Maximum calls including setup: {plan.required_calls}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", default="J")
    parser.add_argument("--action", default="jump")
    parser.add_argument("--max-chars", type=int, default=44)
    parser.add_argument("--max-revisions", type=int, default=2)
    parser.add_argument("--max-calls", type=int, default=Limits.max_calls,
                        help="Shared cap including setup and every possible revision")
    parser.add_argument("--max-depth", type=int, default=Limits.max_depth,
                        help="Maximum dependency path length in one round")
    parser.add_argument("--plan", type=Path, help="Read a planner proposal from a JSON file")
    parser.add_argument("--provider", choices=("offline", "openai"), default="offline",
                        help="Writer and critic provider. OpenAI sends data and can incur charges.")
    args = parser.parse_args(argv)
    roles = None
    try:
        task = Task(args.key, args.action, args.max_chars, args.max_revisions)
        limits = Limits(args.max_calls, args.max_depth)

        def file_planner(goal, max_revisions):
            return json.loads(args.plan.read_text(encoding="utf-8-sig"))

        provider = file_planner if args.plan else offline_planner
        if args.provider == "openai":
            roles = OpenAIRoles(load_key())
            print(f"Live writer and critic: {MODEL}")
        print(task.goal, flush=True)
        history, registry = execute(task, provider=provider, limits=limits,
                                    on_plan=show_plan, roles=roles)
    except (ModelError, sqlite3.Error) as exc:
        message = str(exc) if isinstance(exc, ModelError) else "Local usage ledger unavailable."
        print(f"Stopped: {message}", file=sys.stderr)
        return 3
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    finally:
        if roles is not None:
            print(roles.meter.summary(), flush=True)
    for i, attempt in enumerate(history, 1):
        print(f"{i}. {attempt.draft}")
        for issue in attempt.criticism + attempt.failures:
            print(f"   {issue}")
    for agent in registry:
        parent = registry.get(agent.parent_id).role if agent.parent_id else "root"
        print(f"{agent.role} ({parent}) | {agent.state.value} | calls {agent.calls}")
    print(f"Agent calls used: {sum(a.calls for a in registry)}/{limits.max_calls}")
    print("ACCEPTED" if history[-1].accepted else "UNRESOLVED")
    return 0 if history[-1].accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
