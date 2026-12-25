"""Check structured interface proposals and return corrections to their owners."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import re

from app.registry import AgentFactory, Registry


FIELDS = {
    "endpoint": r"/[A-Za-z0-9_/-]{1,120}",
    "id_field": r"[A-Za-z_][A-Za-z0-9_]{0,63}",
    "id_type": r"integer|string|uuid",
}
ROLES = {"Frontend": tuple(FIELDS), "Backend": tuple(FIELDS),
         "Database": ("id_field", "id_type")}
CHECKER = "Integration verifier"


def validate_fields(values, allowed):
    if not isinstance(values, dict) or not set(values) <= set(allowed):
        raise ValueError("Unexpected interface fields")
    for key, value in values.items():
        if not isinstance(value, str) or not re.fullmatch(FIELDS[key], value):
            raise ValueError(f"Invalid {key}")


def validate_spec(spec):
    if not isinstance(spec, dict) or set(spec) != {"goal", "requirements", "artifacts"}:
        raise ValueError("Expected goal, requirements and artifacts")
    goal = spec["goal"]
    if not isinstance(goal, str) or not goal.strip() or not goal.isprintable() or len(goal) > 500:
        raise ValueError("Give a short single-line goal")
    validate_fields(spec["requirements"], FIELDS)
    artifacts = spec["artifacts"]
    if not isinstance(artifacts, dict) or artifacts.keys() != ROLES.keys():
        raise ValueError("Provide one Frontend, Backend and Database artifact")
    for role, fields in ROLES.items():
        validate_fields(artifacts[role], fields)


def inspect_contract(goal, requirements, artifacts):
    """Agreement alone cannot override a requirement. Never infer a disputed value."""
    validate_spec(dict(goal=goal, requirements=requirements, artifacts=artifacts))
    findings = []
    for key in FIELDS:
        observed = {role: artifacts[role].get(key) for role in ROLES if key in ROLES[role]}
        expected = requirements.get(key)
        if expected is None:
            if None in observed.values() or len(set(observed.values())) != 1:
                findings.append(dict(field=key, observed=observed, expected=None, owners=[]))
        else:
            owners = [role for role, value in observed.items() if value != expected]
            if owners:
                findings.append(dict(field=key, observed=observed, expected=expected, owners=owners))
    return findings


def revise(goal, role, artifact, changes):
    """Offline specialists edit their own proposed fields only."""
    return {**artifact, **changes}


def render(values):
    return json.dumps(values, sort_keys=True)


def integrate(spec, *, max_revisions=1, workers=2, editor=revise):
    validate_spec(spec)
    if type(max_revisions) is not int or not 0 <= max_revisions <= 2:
        raise ValueError("Allow zero to two correction rounds")
    if type(workers) is not int or not 1 <= workers <= 3:
        raise ValueError("Choose one to three workers")
    goal, rules = spec["goal"], deepcopy(spec["requirements"])
    artifacts = deepcopy(spec["artifacts"])
    registry = Registry(max_agents=4, max_depth=1)
    factory = AgentFactory(registry, {CHECKER: inspect_contract, "edit": editor})
    verifier = factory.create(CHECKER)
    team = {role: factory.create("edit", parent_id=verifier.id, label=role) for role in ROLES}
    history = []
    seen = set()
    for index in range(max_revisions + 1):
        findings = verifier.run(goal, rules, artifacts)
        history.append(dict(artifacts=deepcopy(artifacts), findings=findings))
        if not findings:
            status = "verified"
            break
        if any(item["expected"] is None for item in findings):
            status = "needs decision"
            break
        if render(artifacts) in seen:
            status = "stalled"
            break
        if index == max_revisions:
            status = "revision limit"
            break
        seen.add(render(artifacts))
        edits = {}
        for item in findings:
            for owner in item["owners"]:
                edits.setdefault(owner, {})[item["field"]] = item["expected"]
        # Each editor gets a private copy. Recheck the combined batch before publishing.
        with ThreadPoolExecutor(max_workers=workers) as pool:
            pending = {role: pool.submit(team[role].run, goal, role, artifacts[role].copy(),
                                         changes.copy()) for role, changes in edits.items()}
            for role, future in pending.items():
                updated = future.result()
                validate_fields(updated, ROLES[role])
                for key in ROLES[role]:
                    if key not in edits[role] and updated.get(key) != artifacts[role].get(key):
                        raise ValueError("Editor changed an unassigned field")
                artifacts[role] = updated.copy()

    children = [dict(id=agent.id, parent_id=verifier.id, role=role, calls=agent.calls,
                     objective=f"Provide the {role} interface", answer=render(artifacts[role]),
                     artifact=artifacts[role], children=[]) for role, agent in team.items()]
    tree = dict(id=verifier.id, parent_id=None, role=CHECKER, calls=verifier.calls,
                objective=goal, answer=render(artifacts["Backend"]) if not findings else status,
                children=children)
    return dict(kind="interface", provider="offline", tree=tree, requirements=rules,
                history=history, status=status, calls=sum(a.calls for a in registry))


def checked_spec(result):
    """Recompute compatibility from actual artifacts at the storage boundary."""
    tree = result["tree"]
    children = tree["children"]
    artifacts = {child["role"]: child["artifact"] for child in children}
    spec = dict(goal=tree["objective"], requirements=result["requirements"], artifacts=artifacts)
    validate_spec(spec)
    if (result["status"] != "verified" or len(children) != len(ROLES)
            or inspect_contract(**spec) or tree["answer"] != render(artifacts["Backend"])
            or any(child["answer"] != render(child["artifact"]) for child in children)):
        raise ValueError("Cannot publish an unverified interface")
    return spec
