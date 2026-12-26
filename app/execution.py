"""Run trusted local integration tests, diagnose failures and retest scoped edits."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
import sqlite3

from app.integration import checked_spec, render, revise
from app.registry import AgentFactory, Registry
from app.user_service import decode, fetch, read_ids, seed, serve


OPTIONS = {"Frontend": ("read_key", ("users", "items")),
           "Backend": ("write_key", ("users", "items")),
           "Database": ("order", ("asc", "desc"))}
REQUIRED = {"Frontend": {"read_key": "users"}, "Backend": {"write_key": "users"},
            "Database": {"order": "asc"}}
SAMPLES = {"integer": [2, 10], "string": ["alpha", "beta"],
           "uuid": ["00000000-0000-4000-8000-000000000001",
                    "00000000-0000-4000-8000-000000000002"]}


def validate_settings(settings):
    if not isinstance(settings, dict) or settings.keys() != OPTIONS.keys():
        raise ValueError("Expected Frontend, Backend and Database runtime settings")
    for role, (key, choices) in OPTIONS.items():
        values = settings[role]
        if not isinstance(values, dict) or set(values) != {key} or values[key] not in choices:
            raise ValueError(f"Invalid {role} runtime setting. Choose {key} from {choices}")


def run_suite(goal, spec, settings, *, decoder=None):
    """Observe each layer independently so downstream symptoms do not assign blame."""
    validate_settings(settings)
    decoder = decoder or decode
    front, back, store = (spec["artifacts"][r] for r in ("Frontend", "Backend", "Database"))
    expected = list(SAMPLES[store["id_type"]])
    checks = []

    def check(name, want, got, owner=None):
        checks.append(dict(name=name, expected=want, actual=got, owner=owner,
                           passed=render(want) == render(got)))

    # The server thread reads this connection only after seeding and direct checks.
    with closing(sqlite3.connect(":memory:", check_same_thread=False)) as db:
        seed(db, store["id_type"], reversed(expected))
        check("SQLite ID order", expected, read_ids(db, settings["Database"]["order"]), "Database")
        field = front["id_field"]
        key = settings["Frontend"]["read_key"]
        reference = {"users": [{field: value} for value in expected]}
        check("Client reads known response", expected, decoder(reference, key, field), "Frontend")
        with serve(db, back, settings) as port:
            status, body = fetch(port, front["endpoint"])
            check("GET user list", 200, status)
            check("API collection key", ["users"], sorted(body) if isinstance(body, dict) else None,
                  "Backend")
            check("Client receives ordered IDs", expected, decoder(body, key, field))
            missing, _ = fetch(port, front["endpoint"] + "/missing")
            check("Unknown route", 404, missing)
    return checks


def diagnose(goal, checks, settings):
    fixes = {}
    for check in checks:
        owner = check["owner"]
        if check["passed"] or not owner:
            continue
        # A failure with the required setting already applied needs investigation.
        if settings[owner] != REQUIRED[owner]:
            fixes[owner] = REQUIRED[owner].copy()
    return fixes


def execute(result, settings, *, max_repairs=1, workers=2, editor=revise):
    """Only a compatible interface contract may reach the execution agent."""
    spec = checked_spec(result)
    validate_settings(settings)
    if type(max_repairs) is not int or not 0 <= max_repairs <= 2:
        raise ValueError("Allow zero to two repair rounds")
    if type(workers) is not int or not 1 <= workers <= 3:
        raise ValueError("Choose one to three workers")
    goal = spec["goal"]
    registry = Registry(max_agents=5)
    factory = AgentFactory(registry, {"Verifier": diagnose, "Tester": run_suite, "edit": editor})
    verifier = factory.create("Verifier")
    tester = factory.create("Tester", parent_id=verifier.id)
    agents = {role: factory.create("edit", parent_id=tester.id, label=role) for role in OPTIONS}
    current = deepcopy(settings)
    runs = []
    seen = set()
    for index in range(max_repairs + 1):
        checks = tester.run(goal, spec, current)
        fixes = verifier.run(goal, checks, current)
        attempt = dict(settings=deepcopy(current), checks=checks, repairs={})
        runs.append(attempt)
        if checks and all(check["passed"] for check in checks):
            status = "passed"
            break
        if not fixes or render(current) in seen:
            status = "unresolved"
            break
        if index == max_repairs:
            status = "repair limit"
            break
        seen.add(render(current))
        attempt["repairs"] = deepcopy(fixes)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            pending = {role: pool.submit(agents[role].run, goal, role, current[role].copy(), edit)
                       for role, edit in fixes.items()}
            for role, future in pending.items():
                current[role] = future.result()
        validate_settings(current)
    return dict(status=status, runs=runs, settings=current,
                calls={agent.role: agent.calls for agent in registry})


def verify_execution(result):
    """Run a fresh suite on the final settings before the workspace commits them."""
    spec = checked_spec(result)
    report = result["execution"]
    if result.get("accepted") is not True or report["status"] != "passed" or not report["runs"]:
        raise ValueError("Execution did not pass")
    final = report["runs"][-1]
    checks = run_suite(spec["goal"], spec, report["settings"])
    if (not checks or not all(c["passed"] for c in checks)
            or final["settings"] != report["settings"] or final["checks"] != checks):
        raise ValueError("Execution evidence failed validation")
