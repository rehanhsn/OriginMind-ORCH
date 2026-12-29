"""Measure what independent review adds to verification on fresh offline hints."""
import argparse
import json

from .benchmark import self_check
from .benchmark_cases import Case
from .critic import review_hint, verify_hint
from .team import Task, offline_revision


def hint(name, key, action, draft, correct, limit=44):
    return Case(name, Task(key, action, limit, max_revisions=1), draft, correct)


# Fixed, hand-labelled probes. Keep these out of benchmark_cases and router fitting.
CASES = (
    hint("direct", "R", "rotate tile", "Press R to rotate tile.", True),
    hint("compact", "Tab", "cycle tools", "Tab: cycle tools", True),
    hint("use-item", "M", "use medkit", "Press M to use medkit.", True),
    hint("two-verbs", "B", "press button", "Press B to press button.", True),
    hint("tap", "Q", "open map", "Tap Q to open map.", True),
    hint("key-last", "C", "duck", "To duck, press C.", True),
    hint("with-key", "Space", "climb", "Climb with Space.", True),
    hint("using-key", "E", "board train", "Board train using E.", True),
    hint("wrong-control", "L", "lock door", "Press K to lock door.", False),
    hint("wrong-object", "N", "read note", "Press N to read book.", False),
    hint("no-key", "T", "place torch", "Place torch.", False),
    hint("tight-limit", "Enter", "send message", "Press Enter to send message.", False, 19),
    hint("never", "U", "unlock gate", "Never press U to unlock gate.", False),
    hint("without", "X", "cancel trade", "Cancel trade without pressing X.", False),
    hint("either", "A", "move west", "Press either A or D to move west.", False),
    hint("tentative", "Y", "confirm order", "Press Y to confirm order?", False),
    hint("sequence", "S", "save game", "Press S then press K to save game.", False),
    hint("instead", "D", "dive", "Instead of D, press J to dive.", False),
    hint("uncertain", "W", "walk north", "Possibly press W to walk north.", False),
    hint("alternative", "Esc", "close menu", "Press Esc to close menu or quit.", False),
    hint("triple", "I", "inspect crate", "Press I three times to inspect crate.", False),
    hint("modifier", "Z", "undo move", "Press Z with Shift to undo move.", False),
    hint("delay", "K", "kick ball", "Press K after ten seconds to kick ball.", False),
    hint("hold", "O", "open hatch", "Press O for five seconds to open hatch.", False),
)


def attempt(task, draft, critic, check):
    """Decision stage. Only the evaluator can see a case label."""
    review = review_hint(task, draft).feedback if critic else ()
    failures = check(task, draft) if check else ()
    revised = bool(review or failures)
    final = offline_revision(task, draft) if revised else draft
    recheck = check(task, final) if check and revised else ()
    return dict(review=review, failures=failures, recheck=recheck, final=final,
                revised=revised, delivered=not recheck, reviews=int(critic),
                checks=(1 + int(revised)) if check else 0)


def run_case(case):
    # Literal checks reuse the author's rules as a gate, including after a rewrite.
    paths = {
        "verify": (False, verify_hint),
        "critic": (True, None),
        "verify+critic": (True, verify_hint),
        "literal": (False, self_check),
        "literal+critic": (True, self_check),
    }
    outcomes = {name: attempt(case.task, case.draft, critic, check)
                for name, (critic, check) in paths.items()}
    for result in outcomes.values():
        result["success"] = result["delivered"] and case.grade(result["final"])
    return dict(name=case.name, goal=case.task.goal, draft=case.draft,
                initially_correct=case.grade(case.draft), outcomes=outcomes)


def summarize(rows, name):
    results = [row["outcomes"][name] for row in rows]
    return dict(
        tasks=len(rows),
        successes=sum(r["success"] for r in results),
        bad_deliveries=sum(r["delivered"] and not r["success"] for r in results),
        withheld=sum(not r["delivered"] for r in results),
        reviews=sum(r["reviews"] for r in results),
        checks=sum(r["checks"] for r in results),
        rewrites=sum(r["revised"] for r in results),
        rewrites_of_correct=sum(row["initially_correct"] and r["revised"]
                                for row, r in zip(rows, results)),
        fixed=sum(not row["initially_correct"] and r["success"]
                  for row, r in zip(rows, results)),
        regressions=sum(row["initially_correct"] and not r["success"]
                        for row, r in zip(rows, results)),
    )


def paired(rows, gate):
    """Count both directions. Equal overall scores can hide offsetting mistakes."""
    gains, losses, extra_rewrites = [], [], []
    for row in rows:
        outcomes = row["outcomes"]
        before, after = outcomes[gate], outcomes[gate + "+critic"]
        if before["success"] != after["success"]:
            (gains if after["success"] else losses).append(row["name"])
        if after["revised"] and not before["revised"]:
            extra_rewrites.append(row["name"])
    return dict(gains=gains, losses=losses, ties=len(rows) - len(gains) - len(losses),
                extra_rewrites=extra_rewrites)


def compare(case_name=None):
    rows = [run_case(c) for c in CASES if case_name is None or c.name == case_name]
    if not rows:
        raise ValueError("Unknown comparison case")
    return dict(mode="offline", api_calls=0, tasks=len(rows),
                summary={name: summarize(rows, name) for name in rows[0]["outcomes"]},
                adding_critic={gate: paired(rows, gate) for gate in ("verify", "literal")},
                cases=rows)


def display(report):
    print(f"Offline | {report['tasks']} paired hints | at most one rewrite | no API calls")
    print(f"{'Path':<16} {'Success':>8} {'Bad':>5} {'Held':>5} {'Reviews':>8} {'Checks':>7} {'Rewrites':>9}")
    for name, s in report["summary"].items():
        score = f"{s['successes']}/{s['tasks']}"
        print(f"{name:<16} {score:>8} {s['bad_deliveries']:>5} {s['withheld']:>5} "
              f"{s['reviews']:>8} {s['checks']:>7} {s['rewrites']:>9}")
    for gate, effect in report["adding_critic"].items():
        print(f"Add critic to {gate} | {len(effect['gains'])} gains | "
              f"{len(effect['losses'])} losses | {effect['ties']} ties | "
              f"{len(effect['extra_rewrites'])} extra rewrites")
        for key in ("gains", "losses"):
            if effect[key]:
                print(f"  {key}: {', '.join(effect[key])}")
    if report["tasks"] == 1:
        case = report["cases"][0]
        print(case["goal"])
        print("Draft:", case["draft"])
        for name, result in case["outcomes"].items():
            verdict = "correct" if result["success"] else "incorrect"
            if not result["delivered"]:
                verdict = "withheld"
            print(f"{name} | {verdict} | {result['final']}")
            for step in ("review", "failures", "recheck"):
                if result[step]:
                    print(f"  {step}: {' '.join(result[step])}")
    print("Scripted hints only. Verify requires exact wording. Literal checks key, action and length.")


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--case", choices=[case.name for case in CASES], help="Trace one draft")
    parser.add_argument("--json", action="store_true", help="Include decisions and paired outcomes")
    args = parser.parse_args(argv)
    report = compare(args.case)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
