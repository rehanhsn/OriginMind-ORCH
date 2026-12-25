"""Execute a tree of text assignments. Only Python creates and links agents."""
from dataclasses import dataclass

from models import valid_text
from registry import AgentFactory, Registry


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


def delegate(goal, decide, limits=Limits()):
    """Return the completed tree or raise. Each accepted assignment runs once
    to decide, plus one synthesis call if it delegates.
    """
    if not valid_text(goal, 500):
        raise ValueError("Give a one-line goal of at most 500 printable characters")
    registry = Registry(max_agents=limits.max_agents, max_children=limits.max_children,
                        max_depth=limits.max_depth)
    factory = AgentFactory(registry, {"contribute": decide})
    root = factory.create("contribute", label="Coordinator")
    # Reserve the root call. Charge a whole batch up front so that a grandchild
    # can never spend a sibling's first call or a parent's synthesis call.
    spare_calls = limits.max_calls - 1

    def visit(agent, objective, ancestors):
        nonlocal spare_calls
        path = ancestors + (normalize(objective),)
        capacity = 0
        if len(ancestors) < limits.max_depth:
            capacity = min(limits.max_children, limits.max_agents - len(registry),
                           max(0, spare_calls - 1))
        reply = agent.run(objective, agent.role, capacity, ())
        answer, assignments = validate(reply, capacity, path)
        children = []
        if assignments:
            spare_calls -= len(assignments) + 1
            team = [(factory.create("contribute", label=role, parent_id=agent.id), task)
                    for role, task in assignments]
            children = [visit(child, task, path) for child, task in team]
            reports = tuple({key: node[key] for key in ("role", "objective", "answer")}
                            for node in children)
            reply = agent.run(objective, agent.role, 0, reports)
            answer, _ = validate(reply, 0, path)
        return {"id": agent.id, "parent_id": agent.parent_id, "role": agent.role,
                "objective": objective, "capacity": capacity, "calls": agent.calls, "answer": answer,
                "children": children}

    tree = visit(root, goal.strip(), ())
    return {"tree": tree, "agents": len(registry),
            "calls": sum(agent.calls for agent in registry)}
