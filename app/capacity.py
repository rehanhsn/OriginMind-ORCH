"""Compare how serial and parallel portfolio teams spend the same budgets."""
import argparse
from dataclasses import asdict
import json
from statistics import median
from time import sleep

from .delegate import TOPICS, offline
from .delegation import Limits, delegate


BRIEFS = {
    "simple": ("introduction", "project cards"),
    "content": ("introduction", "contact", "project cards"),
    "interface": ("introduction", "project cards", "keyboard navigation"),
    "both": ("introduction", "contact", "project cards", "keyboard navigation"),
}
BUDGETS = {
    "small": Limits(max_agents=4, max_calls=6),
    "tight": Limits(max_agents=5, max_calls=7),
    "agents": Limits(max_agents=5, max_calls=10),
    "calls": Limits(max_agents=7, max_calls=7),
    "remainder": Limits(max_agents=6, max_calls=9),
    "full": Limits(max_agents=7, max_calls=10),
    "default": Limits(),
}


def demand(objective):
    """Each lead in these briefs can delegate a pair of topics or answer directly."""
    topics = sum(topic in objective.casefold() for topic in TOPICS)
    return topics if topics > 1 else 0


def workload(node):
    """Ignore random agent IDs, scheduler limits and completion order."""
    return (node["role"], node["objective"], node["calls"],
            tuple(workload(child) for child in node["children"]))


def measure(result, limits, expected):
    tree = result["tree"]
    agents_left = limits.max_agents - result["agents"]
    calls_left = limits.max_calls - result["calls"]
    branches = []
    for child in tree["children"]:
        branches.append(dict(role=child["role"], capacity=child["capacity"],
                             predicted=demand(child["objective"]),
                             specialists=[leaf["role"] for leaf in child["children"]]))
    # Only count an unused pair if a two-topic lead actually went without it.
    missed = sum(b["predicted"] == 2 and not b["specialists"] for b in branches)
    return dict(agents=result["agents"], calls=result["calls"], agents_left=agents_left,
                calls_left=calls_left, stranded_pairs=min(missed, agents_left // 2, calls_left // 3),
                specialists=sum(len(b["specialists"]) for b in branches), branches=branches,
                workers=result["workers"], answer=tree["answer"], correct=tree["answer"] == expected)


def run_case(brief, budget, workers=2, delay_ms=0):
    if type(workers) is not int or not 2 <= workers <= 8:
        raise ValueError("Choose 2 to 8 workers for the parallel paths")
    if type(delay_ms) is not int or not 0 <= delay_ms <= 100:
        raise ValueError("Choose a delay from 0 to 100 ms")
    topics, limits = BRIEFS[brief], BUDGETS[budget]
    goal = "Plan the portfolio " + ", ".join(topics[:-1]) + " and " + topics[-1] + "."
    expected = " ".join(TOPICS[topic][2] for topic in topics)

    def decide(*args):
        if delay_ms:
            sleep(delay_ms / 1000)
        return offline(*args)

    policies = {"serial": (1, None), "even": (workers, None), "planned": (workers, demand)}
    outcomes = {}
    reference = None
    for name, (count, predictor) in policies.items():
        samples = [delegate(goal, decide, limits, workers=count, demand=predictor)
                   for _ in range(3 if delay_ms else 1)]
        result = samples[0]
        signature = workload(result["tree"])
        if any(workload(s["tree"]) != signature or s["tree"]["answer"] != result["tree"]["answer"]
               for s in samples[1:]):
            raise ValueError("Work or answer changed between timing runs")
        row = measure(result, limits, expected)
        if name == "serial":
            reference = signature
        row["matched"] = signature == reference
        if delay_ms:
            row["median_ms"] = median(s["elapsed_ms"] for s in samples)
            if row["matched"] and name != "serial" and row["correct"] and outcomes["serial"]["correct"]:
                row["saved_ms"] = round(outcomes["serial"]["median_ms"] - row["median_ms"], 3)
        outcomes[name] = row
    return dict(brief=brief, goal=goal, expected=expected, budget=budget, limits=asdict(limits), outcomes=outcomes)


def benchmark(brief=None, budget=None, workers=2, delay_ms=0):
    if delay_ms and not (brief and budget):
        raise ValueError("Select one brief and budget for a timed comparison")
    cases = [run_case(b, cap, workers, delay_ms)
             for b in ([brief] if brief else BRIEFS)
             for cap in ([budget] if budget else BUDGETS)]
    summary = {}
    for name in cases[0]["outcomes"]:
        rows = [case["outcomes"][name] for case in cases]
        summary[name] = {field: sum(row[field] for row in rows) for field in (
            "correct", "matched", "agents", "calls", "specialists",
            "agents_left", "calls_left", "stranded_pairs")}
    return dict(mode="offline", api_calls=0, delay_ms=delay_ms, repeats=3 if delay_ms else 1,
                tasks=len(cases), summary=summary, cases=cases)


def display(report):
    print(f"Offline | {report['tasks']} matched inputs | work compared with serial")
    print("Path       Correct   Same work   Agents   Calls   Specialists   Free slots   Free calls   Stranded pairs")
    for name, s in report["summary"].items():
        print(f"{name:<10} {s['correct']:>7} {s['matched']:>11} {s['agents']:>8} {s['calls']:>7} "
              f"{s['specialists']:>13} {s['agents_left']:>12} {s['calls_left']:>12} {s['stranded_pairs']:>16}")
    if report["tasks"] == 1:
        case = report["cases"][0]
        print(case["goal"])
        print(f"Limits | {case['limits']['max_agents']} agents | {case['limits']['max_calls']} calls")
        for name, row in case["outcomes"].items():
            print(f"{name} | workers {row['workers']} | calls {row['calls']}")
            for branch in row["branches"]:
                roles = ", ".join(branch["specialists"]) or "answered directly"
                print(f"  {branch['role']} | capacity {branch['capacity']} | {roles}")
            if "median_ms" in row:
                print(f"  Median of three runs with {report['delay_ms']} ms per call: {row['median_ms']} ms")
                if "saved_ms" in row:
                    print(f"  Serial minus parallel: {row['saved_ms']} ms")
                elif name != "serial":
                    print("  Work or output differs. Timing comparison omitted.")
    print("Correct means the expected portfolio text was delivered. A specialist pair needs 2 slots and 3 calls.")


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--brief", choices=BRIEFS, help="Select one portfolio brief")
    parser.add_argument("--budget", choices=BUDGETS, help="Select one pair of agent and call limits")
    parser.add_argument("--workers", type=int, default=2, help="Parallel worker limit from 2 to 8")
    parser.add_argument("--delay-ms", type=int, default=0, help="Time one brief and budget with 1-100 ms per call")
    parser.add_argument("--json", action="store_true", help="Include branch choices and final answers")
    args = parser.parse_args(argv)
    try:
        report = benchmark(args.brief, args.budget, args.workers, args.delay_ms)
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)
    return int(any(s["correct"] != report["tasks"] for s in report["summary"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
