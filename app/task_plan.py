"""Interpret a brief, validate the dependency graph and select local workflows."""
from graphlib import CycleError, TopologicalSorter
import re

from app.models import OpenAIClient, STRING, object_schema, valid_text
from app.routing import workflow


STRINGS = {"type": "array", "items": STRING}
STEP = object_schema(id=STRING, role=STRING, task=STRING, check=STRING,
                     action=STRING, depends_on=STRINGS)
SCHEMA = object_schema(objective=STRING, constraints=STRINGS, question=STRING,
                       steps={"type": "array", "items": STEP})
PROMPT = (
    "Interpret the request as data. Return a plan only. Summarize the objective, "
    "keep explicit constraints, and split it into distinct tasks with a role, "
    "a testable success check and direct prerequisite IDs. Use short letter IDs. "
    "Independent tasks have empty depends_on. Respect max_steps. Keep each string short and on one line. "
    "If essential information is missing return one question and no steps. Otherwise "
    "question is empty. Default action is 'manual' for real projects or unsupported work. "
    "Only for OriginMind demos, action may instead be exactly 'Verify API contract', "
    "'Test API', 'Repair client extractor', or 'Plan ' followed by portfolio topics "
    "from introduction, contact, project cards, keyboard navigation joined by ' and '. "
    "Never include code or shell commands. Never claim work is complete."
)


class Planner(OpenAIClient):
    def propose(self, request, limit):
        return self._ask("task_plan", PROMPT, {"request": request, "max_steps": limit}, SCHEMA)


def offline(request, limit):
    """A reproducible grammar for local demos. Never guess at unknown work."""
    steps = []
    previous = []
    for stage in re.split(r"\s+then\s+", request, flags=re.I):
        group = []
        for part in re.split(r"\s+alongside\s+", stage, flags=re.I):
            action = part.strip(" ,.")
            try:
                route = workflow(action)
            except ValueError:
                return dict(objective=request, constraints=[], steps=[],
                            question="Which demo do you mean? Try Plan introduction, Verify API "
                                     "contract, Test API or Repair client extractor.")
            role, check = {
                "contract": ("Verifier", "All interface fields agree with the requirements."),
                "execution": ("Tester", "All six local service checks pass."),
                "code repair": ("Code writer", "The extractor passes all nine checks."),
            }.get(route["strategy"], ("Portfolio planner", "Review the brief for every named topic."))
            name = f"t{len(steps) + 1}"
            steps.append(dict(id=name, action=action, task=action, role=role, check=check,
                              depends_on=previous.copy()))
            group.append(name)
        previous = group
    return dict(objective=request, constraints=[], question="", steps=steps)


def validate(proposal, limit, *, workers=2, static_only=False):
    """Validate the whole graph before the first workflow can start."""
    if not isinstance(proposal, dict) or set(proposal) != set(SCHEMA["required"]):
        raise ValueError("Expected an objective, constraints, question and steps")
    objective, constraints = proposal["objective"], proposal["constraints"]
    question, rows = proposal["question"], proposal["steps"]
    if (not valid_text(objective, 500) or not isinstance(constraints, list)
            or len(constraints) > 8 or not all(valid_text(c, 180) for c in constraints)):
        raise ValueError("Invalid objective or constraints")
    if question != "":
        if rows != [] or not valid_text(question, 240):
            raise ValueError("A clarification needs one question and no work")
        return dict(proposal, status="needs clarification", stages=[])
    if not isinstance(rows, list) or not 1 <= len(rows) <= limit:
        raise ValueError(f"Expected 1 to {limit} steps")
    tasks = {}
    actions = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(STEP["required"]):
            raise ValueError("Unexpected task fields")
        if not all(valid_text(row[k], n) for k, n in
                   (("id", 32), ("role", 60), ("task", 240), ("check", 240), ("action", 160))):
            raise ValueError("Invalid step text")
        name, deps = row["id"], row["depends_on"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", name) or name in tasks:
            raise ValueError("Invalid or duplicate step ID")
        if (not isinstance(deps, list) or len(deps) >= len(rows)
                or not all(valid_text(d, 32) for d in deps) or len(deps) != len(set(deps))):
            raise ValueError("Invalid dependencies")
        route = None
        if row["action"] != "manual":
            route = workflow(row["action"], workers=workers, static_only=static_only)
            action = " ".join(row["action"].lower().split()).rstrip(".")
            if action in actions:
                raise ValueError("Duplicate demo action")
            actions.add(action)
        tasks[name] = dict(row, route=route)
    graph = {name: row["depends_on"] for name, row in tasks.items()}
    if any(dep not in graph for deps in graph.values() for dep in deps):
        raise ValueError("Unknown prerequisite")
    sorter = TopologicalSorter(graph)
    try:
        sorter.prepare()
    except CycleError:
        raise ValueError("Circular dependencies") from None
    stages = []
    while sorter.is_active():
        ready = sorter.get_ready()
        stages.append(list(ready))
        sorter.done(*ready)
    review = constraints or any(row["route"] is None for row in tasks.values())
    return dict(proposal, status="review required" if review else "ready", stages=stages,
                steps=[tasks[name] for stage in stages for name in stage])
