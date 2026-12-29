"""Execute a tree of text assignments. Only Python creates and links agents."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from threading import Lock
from time import perf_counter

from .models import valid_text
from .registry import AgentFactory, Registry


@dataclass(frozen=True)
class Limits:
    max_agents: int = 8
    max_children: int = 3
    max_depth: int = 3
    max_calls: int = 12

    def __post_init__(self):
        # Hard ceilings also keep recursion and output bounded for CLI users.
        for name, low, high in (("max_agents", 1, 32), ("max_children", 0, 3),
                                ("max_depth", 0, 8), ("max_calls", 1, 64)):
            value = getattr(self, name)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{name} must be an integer from {low} to {high}")


def normalize(text):
    return " ".join(text.casefold().split())


def validate(reply, capacity, ancestors):
    """Check the complete batch before registering even its first child."""
    if not isinstance(reply, dict) or set(reply) != {"answer", "children"}:
        raise ValueError("Expected an answer and a list of children")
    answer, children = reply["answer"], reply["children"]
    if not isinstance(children, list) or len(children) > capacity:
        raise ValueError(f"Expected a list of at most {capacity} children")
    if not children:
        if not valid_text(answer, 600):
            raise ValueError("Expected a short, nonempty answer")
        return answer.strip(), []
    if answer != "":
        raise ValueError("Choose either an answer or delegation")
    assignments = []
    seen = set(ancestors)
    for child in children:
        if not isinstance(child, dict) or set(child) != {"role", "objective"}:
            raise ValueError("A child needs only a role and an objective")
        role, objective = child["role"], child["objective"]
        if not valid_text(role, 60) or not valid_text(objective, 300):
            raise ValueError("Invalid role or objective")
        key = normalize(objective)
        if key in seen:
            raise ValueError("Repeated sibling or ancestor objective")
        seen.add(key)
        assignments.append((role.strip(), objective.strip()))
    return "", assignments


def share(total, count, index):
    """Give any remainder to earlier assignments, independent of completion order."""
    return total // count + int(index < total % count)


def quotas(objectives, agents, calls, demand=None):
    """Reserve whole predicted teams in order, then divide the remaining budget.

    Each branch already has its own agent and first decision. Predictions
    only affect the split. They cannot create agents or increase either cap.
    """
    reserved = []
    for objective in objectives:
        size = demand(objective) if demand is not None else 0
        if type(size) is not int or size < 0:
            raise ValueError("Expected a nonnegative integer for branch demand")
        if size and size <= agents and size + 1 <= calls:
            agents -= size
            calls -= size + 1
            reserved.append((size, size + 1))
        else:
            reserved.append((0, 0))
    count = len(reserved)
    return [(a + share(agents, count, i), c + share(calls, count, i))
            for i, (a, c) in enumerate(reserved)]


def delegate(goal, decide, limits=Limits(), *, workers=1, demand=None):
    """Synchronous entry point. Close the pool before reporting usage or failure."""
    if type(workers) is not int or not 1 <= workers <= 8:
        raise ValueError("workers must be an integer from 1 to 8")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return asyncio.run(_execute(goal, decide, limits, workers, pool, demand))


async def _execute(goal, decide, limits, workers, pool, demand):
    """Return the completed tree or raise. Each accepted assignment runs once
    to decide, plus one synthesis call if it delegates.
    """
    if not valid_text(goal, 500):
        raise ValueError("Give a one-line goal of at most 500 printable characters")
    registry = Registry(max_agents=limits.max_agents, max_children=limits.max_children,
                        max_depth=limits.max_depth)
    factory = AgentFactory(registry, {"contribute": decide})
    root = factory.create("contribute", label="Coordinator")
    start = perf_counter()
    slots = asyncio.Semaphore(workers)
    lock = Lock()
    active = peak = 0
    failure = None

    def invoke(agent, objective, capacity, reports):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            return agent.run(objective, agent.role, capacity, reports)
        finally:
            with lock:
                active -= 1

    async def call(agent, objective, capacity, path, reports=()):
        nonlocal failure
        async with slots:
            if failure is not None:
                raise failure
            try:
                if workers == 1:
                    reply = invoke(agent, objective, capacity, reports)
                else:
                    reply = await asyncio.get_running_loop().run_in_executor(
                        pool, invoke, agent, objective, capacity, reports)
                return validate(reply, capacity, path)
            except Exception as exc:
                if failure is None:
                    failure = exc
                raise

    # Serial traversal reuses all unspent capacity.
    spare_calls = limits.max_calls - 1

    async def visit(agent, objective, ancestors, agent_slots, extra_calls):
        nonlocal spare_calls
        path = ancestors + (normalize(objective),)
        capacity = 0
        if len(ancestors) < limits.max_depth:
            capacity = min(limits.max_children, agent_slots, max(0, extra_calls - 1))
        answer, assignments = await call(agent, objective, capacity, path)
        children = []
        if assignments:
            count = len(assignments)
            team = [(factory.create("contribute", label=role, parent_id=agent.id), task)
                    for role, task in assignments]
            if workers == 1:
                spare_calls -= count + 1
                for child, task in team:
                    children.append(await visit(child, task, path,
                                                limits.max_agents - len(registry), spare_calls))
            else:
                # Reserve every child's decision and this parent's synthesis.
                # Give each subtree a disjoint share before launching siblings.
                budgets = quotas([task for _, task in team], agent_slots - count,
                                 extra_calls - count - 1, demand)
                children = await asyncio.gather(*(
                    visit(child, task, path, slots_left, calls_left)
                    for (child, task), (slots_left, calls_left) in zip(team, budgets)
                ))
            reports = tuple({key: node[key] for key in ("role", "objective", "answer")}
                            for node in children)
            answer, _ = await call(agent, objective, 0, path, reports)
        return {"id": agent.id, "parent_id": agent.parent_id, "role": agent.role,
                "objective": objective, "capacity": capacity, "calls": agent.calls, "answer": answer,
                "children": children}

    tree = await visit(root, goal.strip(), (), limits.max_agents - 1, spare_calls)
    return {"tree": tree, "agents": len(registry),
            "workers": workers, "peak_active": peak,
            "elapsed_ms": round((perf_counter() - start) * 1000, 3),
            "calls": sum(agent.calls for agent in registry)}
