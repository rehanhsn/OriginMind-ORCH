"""Compare recovery priorities on matched offline portfolio outages."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
from shutil import copyfile
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from . import recovery
from .task_plan import offline, validate


MODES = ("none", "exact", "transfer", "confidence", "environment", "runtime")
VERSIONS = {"A": "1.0", "B": "2.0"}
PROFILE = "practice"
GOOD = "Plan introduction and contact"
BAD = "Plan project cards and keyboard navigation"


@dataclass(frozen=True)
class Case:
    group: str
    actions: tuple[str, ...]
    persistent: tuple[str, ...] = ()
    budget: int = 1
    healthy: bool = False
    release: str = "A"
    switch_to: str | None = None


def cases():
    # Every contested pair appears in both orders. Persistent outages follow
    # the action, never its position or the policy that selected it.
    first = GOOD + " and project cards"
    second = BAD + " and introduction"
    for group, transient, persistent in [
        ("familiar", GOOD, BAD),
        ("related cards", first, second),
        ("related contact", GOOD + " and keyboard navigation", BAD + " and contact"),
        ("reversed outcomes", second, first),
        ("weak overlap", "Plan introduction and project cards", "Plan contact and keyboard navigation"),
    ]:
        yield Case(group, (transient, persistent), (persistent,))
        yield Case(group, (persistent, transient), (persistent,))
    yield Case("healthy", (first, second), healthy=True)
    yield Case("two retries", (first, second), budget=2)


def run(case, mode, path):
    def execute(row, strategy, workers):
        if case.switch_to and row["id"] == "t1" and strategy == "initial":
            release(path.parent, VERSIONS[case.switch_to])
        if not case.healthy and (strategy == "initial" or row["action"] in case.persistent):
            return dict(exit_code=3, failures=["Local workflow failed"], output="")
        return recovery.attempt(row, strategy, workers)

    calls = 0

    def choose(goal, evidence):
        nonlocal calls
        calls += 1
        return recovery.offline(goal, evidence)

    plan = validate(offline(" alongside ".join(case.actions), 4), 4)
    start = perf_counter_ns()
    report = recovery.recover(plan, choose, budget=case.budget, database=path, execute=execute,
                              learn=None if mode == "none" else PROFILE, transfer=mode == "transfer",
                              confidence=mode == "confidence", adaptive=mode == "environment",
                              manifest_root=path.parent, monitor=mode == "runtime")
    elapsed = (perf_counter_ns() - start) / 1_000_000
    actions = {step["id"]: step["action"] for step in plan["steps"]}
    retries = [a for a in report["attempts"] if a["strategy"] != "initial"]
    return dict(group=case.group, mode=mode, actions=case.actions, persistent=case.persistent,
                release=case.release, environment=report.get("environment"),
                switch_to=case.switch_to,
                samples=[a["runtime"] for a in report["attempts"] if "runtime" in a],
                healthy=case.healthy,
                budget=case.budget, retried=[actions[a["step"]] for a in retries],
                recoveries=sum(a["exit_code"] == 0 for a in retries),
                passed=sum(r["exit_code"] == 0 for r in report["results"].values()),
                completed=report["status"] == "completed", planner_calls=calls,
                history=[d.get("learning") for d in report["decisions"]], elapsed_ms=elapsed)


def seed(path, outcomes=(True, True), mode="transfer"):
    # The second brief always gets the opposite outcome. Never score training.
    training = {GOOD: [], BAD: []}
    for passed in outcomes:
        for action, expected in ((GOOD, passed), (BAD, not passed)):
            case = Case("train", (action,), () if expected else (action,))
            row = run(case, mode, path)
            if row["completed"] != expected:
                raise RuntimeError("Unexpected training outcome")
            training[action].append(row["completed"])
    return training


def summarize(rows):
    attempts = sum(len(r["retried"]) for r in rows)
    recovered = sum(r["recoveries"] for r in rows)
    return dict(plans=len(rows), completed=sum(r["completed"] for r in rows),
                tasks=sum(len(r["actions"]) for r in rows), passed=sum(r["passed"] for r in rows),
                attempts=attempts, recovered=recovered, retry_rate=recovered / attempts if attempts else None,
                planner_calls=sum(r["planner_calls"] for r in rows),
                median_ms=median(r["elapsed_ms"] for r in rows) if rows else None,
                api_calls=0, input_tokens=0, output_tokens=0, estimated_usd=0)


def compare(rows):
    return {m: summarize([r for r in rows if r["mode"] == m]) for m in MODES}


def release(root, version):
    # Only the contents of a temporary manifest change. Nothing is installed.
    (root / "requirements.txt").write_text(f"demo-library=={version}\n", encoding="utf8")


def evaluate(scenarios, outcomes, *, revisit=False):
    rows = []
    with TemporaryDirectory() as temp:
        root = Path(temp)
        snapshot = root / "training.db"
        scoped = root / "scoped.db"
        training_by_release = {}
        histories = {"A": outcomes}
        if revisit:
            histories["B"] = tuple(not passed for passed in outcomes)
        for label, history in histories.items():
            release(root, VERSIONS[label])
            training_by_release[label] = seed(snapshot, history)
            if seed(scoped, history, "environment") != training_by_release[label]:
                raise RuntimeError("Training outcomes diverged")
        training = training_by_release["A"]
        for index, case in enumerate(scenarios):
            offset = index % len(MODES)
            for mode in MODES[offset:] + MODES[:offset]:
                # Restore the same starting conditions even after an in-flight switch.
                release(root, VERSIONS[case.release])
                # The seed is closed. Each run can write lessons to its own copy.
                path = root / f"{index}-{mode}.db"
                if mode != "none":
                    copyfile(scoped if mode in ("environment", "runtime") else snapshot, path)
                rows.append(run(case, mode, path))
    groups = dict.fromkeys(r["group"] for r in rows)
    unfamiliar = [r for r in rows if r["budget"] == 1 and not r["healthy"]
                  and training.keys().isdisjoint(r["actions"])]
    return dict(mode="offline simulated outages", training=training, summary=compare(rows),
                training_by_release=training_by_release,
                unfamiliar=compare(unfamiliar),
                groups={g: compare([r for r in rows if r["group"] == g]) for g in groups}, rows=rows)


def challenges(release="A"):
    # Cross the evidence type with both possible outages, in both orders.
    for kind, a, b in (("exact", GOOD, BAD),
                       ("related", GOOD + " and project cards", BAD + " and introduction")):
        for label, persistent in (("usual", b), ("reversed", a)):
            for pair in ((a, b), (b, a)):
                yield Case(f"{kind} {label}", pair, (persistent,), release=release)


def revisits():
    # Both releases have been observed. Replay each under its own outage pattern.
    for label, persistent in (("A", BAD), ("B", GOOD)):
        for pair in ((GOOD, BAD), (BAD, GOOD)):
            yield Case(f"release {label}", pair, (persistent,), release=label)


def switches():
    for start, end, persistent in (("A", "B", GOOD), ("B", "A", BAD)):
        for pair in ((GOOD, BAD), (BAD, GOOD)):
            yield Case(f"{start} to {end}", pair, (persistent,), release=start, switch_to=end)


def surprises():
    # The favorite fails. The second retry tests whether distrust helps or hurts.
    unknown = "Plan introduction and project cards"
    for label, other_failure in (("shared reversal", unknown), ("isolated failure", BAD)):
        for pair in ((BAD, unknown), (unknown, BAD)):
            yield Case(label, (GOOD, *pair), (GOOD, other_failure), budget=2)


def benchmark():
    report = evaluate(cases(), (True, True))
    report["challenges"] = {
        "consistent": evaluate(challenges(), (True, True, True)),
        "contradictory": evaluate(challenges(), (True, True, False)),
    }
    report["environments"] = {
        "unseen release": evaluate(challenges("B"), (True, True, True)),
        "known releases": evaluate(revisits(), (True, True, True), revisit=True),
    }
    report["runtime"] = {
        "mid-run switch": evaluate(switches(), (True, True, True), revisit=True),
        "unexpected retry": evaluate(surprises(), (True, True, True)),
    }
    all_rows = list(report["rows"])
    for section in ("challenges", "environments", "runtime"):
        for suite in report[section].values():
            all_rows.extend(suite["rows"])
    report["overall"] = compare(all_rows)
    return report


def display_groups(groups):
    print(f"{'Group':<22}" + "".join(f"{m:>13}" for m in MODES))
    for group, scores in groups.items():
        values = [f"{s['recovered']}/{s['attempts']}" if s["attempts"] else "-" for s in scores.values()]
        print(f"{group:<22}" + "".join(f"{value:>13}" for value in values))


def display_summary(summary):
    print("Mode        Retry success   Tasks passed   Plans complete   Planner calls   Median ms")
    for mode, s in summary.items():
        retries = f"{s['recovered']}/{s['attempts']} ({s['retry_rate']:.0%})"
        tasks = f"{s['passed']}/{s['tasks']}"
        plans = f"{s['completed']}/{s['plans']}"
        print(f"{mode:<12}{retries:<16}{tasks:<15}{plans:<17}{s['planner_calls']:<16}{s['median_ms']:.2f}")


def display(report):
    print("Original offline comparison with simulated outages and local portfolio workflows")
    display_summary(report["summary"])
    print("\nSuccessful retries by group (both task orders for contested pairs)")
    display_groups({**report["groups"], "Unfamiliar subtotal": report["unfamiliar"]})
    for name, challenge in report["challenges"].items():
        print(f"\nSeparate challenge with {name} history (successful retries)")
        display_groups(challenge["groups"])
    for name, challenge in report["environments"].items():
        print(f"\nDependency change: {name} (successful retries)")
        display_groups(challenge["groups"])
    for name, challenge in report["runtime"].items():
        print(f"\nRuntime: {name} (successful retries)")
        display_groups(challenge["groups"])
    print("\nAll scored plans combined (training excluded)")
    display_summary(report["overall"])
    print("All modes use 0 API calls, 0 model tokens and $0.00. Planner calls are local.")


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--json", action="store_true", help="Include each retry and its learning evidence")
    args = parser.parse_args(argv)
    report = benchmark()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)


if __name__ == "__main__":
    main()
