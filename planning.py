"""Validate a planner's JSON-shaped proposal before creating any workers."""
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
import re


ROLES = ("Writer", "Critic", "Verifier")
SETUP_CALLS = 2  # Coordinator and Planner each run once.


@dataclass(frozen=True)
class Limits:
    max_calls: int = 20  # Two setup calls and up to six three-step rounds.
    max_depth: int = 2

    def __post_init__(self):
        if type(self.max_calls) is not int or self.max_calls < SETUP_CALLS + len(ROLES):
            raise ValueError("Call budget must allow setup and at least one round (5 calls)")
        if type(self.max_depth) is not int or self.max_depth < 0:
            raise ValueError("Plan depth must be a nonnegative integer")


def offline_planner(goal: str, max_revisions: int) -> dict:
    """A repeatable stand-in for a model. The goal is already known to the team."""
    return {
        "steps": [
            {"id": "draft", "role": "Writer", "depends_on": []},
            {"id": "review", "role": "Critic", "depends_on": ["draft"]},
            {"id": "check", "role": "Verifier", "depends_on": ["draft"]},
        ],
        "max_revisions": max_revisions,
    }


@dataclass(frozen=True)
class Step:
    id: str
    role: str
    depends_on: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    steps: tuple[Step, ...]  # Execution order, independent of proposal order.
    max_revisions: int

    @property
    def required_calls(self):
        return SETUP_CALLS + len(self.steps) * (1 + self.max_revisions)


def _parse_steps(rows) -> dict[str, Step]:
    """Copy the approved fields into immutable steps indexed by ID."""
    if not isinstance(rows, list) or len(rows) != len(ROLES):
        raise ValueError("Plan must include one Writer, one Critic and one Verifier")

    steps = {}
    seen_roles = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "role", "depends_on"}:
            raise ValueError("Each step needs exactly id, role and depends_on")
        name, role, deps = row["id"], row["role"], row["depends_on"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", name):
            raise ValueError("Use a short step ID starting with a letter")
        if name in steps:
            raise ValueError(f"Duplicate step ID: {name}")
        if role not in ROLES:
            raise ValueError(f"Unknown role in step {name}")
        if role in seen_roles:
            raise ValueError(f"Duplicate role: {role}")
        if (not isinstance(deps, list) or len(deps) > len(ROLES)
                or not all(isinstance(d, str) for d in deps)
                or len(set(deps)) != len(deps)):
            raise ValueError(f"Step {name} needs a list of distinct dependency IDs")
        steps[name] = Step(name, role, tuple(deps))
        seen_roles.add(role)
    return steps


def _ordered_steps(steps: dict[str, Step], max_depth: int) -> tuple[Step, ...]:
    # TopologicalSorter would otherwise create unknown dependencies as new nodes.
    for step in steps.values():
        for dep in step.depends_on:
            if dep not in steps:
                raise ValueError(f"Unknown dependency for {step.id}: {dep}")
    graph = {s.id: s.depends_on for s in steps.values()}
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError("Dependency cycle: " + " -> ".join(exc.args[1])) from exc

    depths = {}
    writer = next(s.id for s in steps.values() if s.role == "Writer")
    for name in order:
        deps = graph[name]
        if name != writer and writer not in deps:
            raise ValueError(f"Step {name} must depend directly on the Writer")
        depths[name] = 1 + max((depths[d] for d in deps), default=-1)
        if depths[name] > max_depth:
            raise ValueError(f"Step {name} exceeds plan depth {max_depth}")
    return tuple(steps[name] for name in order)


def validate_plan(proposal, *, max_revisions: int, limits: Limits) -> Plan:
    """Check one draft-and-review round. Only the orchestrator can repeat it."""
    if not isinstance(proposal, dict) or set(proposal) != {"steps", "max_revisions"}:
        raise ValueError("A plan needs exactly steps and max_revisions")
    revisions = proposal["max_revisions"]
    if type(revisions) is not int or not 0 <= revisions <= max_revisions:
        raise ValueError(f"Plan revisions must be an integer from 0 to {max_revisions}")

    steps = _parse_steps(proposal["steps"])
    plan = Plan(_ordered_steps(steps, limits.max_depth), revisions)
    if plan.required_calls > limits.max_calls:
        raise ValueError(f"Plan needs up to {plan.required_calls} calls, budget is {limits.max_calls}. "
                         "Reduce the plan's revision count or raise --max-calls.")
    return plan
