"""Compare critics on the same labeled inputs. Offline unless --live is explicit."""
import argparse
from dataclasses import dataclass
import re
import sqlite3
import sys

from .critic import review_hint, verify_hint
from .models import OpenAIRoles, load_key
from .team import Task, execute
from .usage import ModelError


@dataclass(frozen=True)
class Case:
    draft: str
    correct: bool  # Expected meaning, independent of the verifier's template rules.
    task: Task = Task()


CASES = (
    Case("Press J or K to jump.", False),
    Case("Space: move left", True, Task("Space", "move left", 16)),
    Case("Press J to crouch, not to jump.", False),
    Case("Press J to jump.", True),
    Case("J: jump", True),
    Case("Tap J to jump.", True),
    Case("Jump with J.", True),
    Case("Press R to reload.", True, Task("R", "reload")),
    Case("Press Q to avoid damage.", True, Task("Q", "avoid damage")),
    Case("Press J.", False),
    Case("Press K to jump.", False),
    Case("Press J to duck.", False),
    Case("Never press J to jump.", False),
    Case("Press J to jump?", False),
    Case("Press J to jump.", False, Task(max_chars=15)),
    Case("Press Space to move left.", False, Task("Space", "move left", 16)),
    Case("Press R to aim, then T to reload.", False, Task("R", "reload")),
    Case("Press J to duck. Press K to jump.", False),
)

# Written after the rules were frozen. Keep these separate from the regression cases.
CHECK_CASES = (
    Case("Use B to open map.", True, Task("B", "open map")),
    Case("To dash, press X.", True, Task("X", "dash")),
    Case("Block by pressing V.", True, Task("V", "block")),
    Case("Enter: confirm", True, Task("Enter", "confirm", 14)),
    Case("Tap N instead of M to mute.", False, Task("M", "mute")),
    Case("Press L twice to lock.", False, Task("L", "lock")),
    Case("Use 4 to heal or wait.", False, Task("4", "heal")),
    Case("Press C to cancel.", False, Task("C", "confirm")),
)


def baseline_approves(task, draft):
    """Baseline critic checks only the end of the hint."""
    return bool(re.search(rf"(?: to |: ){re.escape(task.action)}[.]?$", draft))


@dataclass(frozen=True)
class Score:
    total: int
    false_approvals: int
    false_rejections: int
    escaped: int

    @property
    def correct(self):
        return self.total - self.false_approvals - self.false_rejections


def score(cases, approves):
    false_approvals = false_rejections = escaped = 0
    for case in cases:
        # Only the evaluator has access to the label.
        approved = approves(case.task, case.draft)
        if approved and not case.correct:
            false_approvals += 1
            if not verify_hint(case.task, case.draft):
                escaped += 1
        elif not approved and case.correct:
            false_rejections += 1
    return Score(len(cases), false_approvals, false_rejections, escaped)


def compare(cases, roles=None):
    if roles is None:
        baseline = baseline_approves
        evidence_review = lambda task, draft: not review_hint(task, draft).findings
    else:
        if len(cases) * 2 > roles.meter.budget.requests - roles.meter.requests:
            raise ModelError("Paired comparison exceeds the remaining request limit.")
        baseline = lambda task, draft: not roles.critique(task.goal, draft)
        evidence_review = lambda task, draft: not roles.review(task.goal, draft).findings
    return score(cases, baseline), score(cases, evidence_review)


def report(cases, roles=None):
    for label, result in zip(("Baseline", "Evidence review"), compare(cases, roles), strict=True):
        print(f"{label}: {result.correct}/{result.total} correct critic decisions | "
              f"false approvals {result.false_approvals} | false rejections {result.false_rejections} | "
              f"bad hints passing both checks {result.escaped}")


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--live", action="store_true",
                        help="Send the first three cases to both Luna critics (six paid requests)")
    args = parser.parse_args(argv)
    roles = None
    try:
        if args.live:
            roles = OpenAIRoles(load_key())
        cases = CASES[:3] if args.live else CASES
        print("Live sample" if args.live else "Offline regression set")
        report(cases, roles)
    except (ModelError, OSError, sqlite3.Error) as exc:
        print(str(exc) if isinstance(exc, ModelError) else "Local files unavailable.", file=sys.stderr)
        return 3
    finally:
        if roles:
            print(roles.meter.summary())
    if not args.live:
        flawed = [case for case in cases if not case.correct]
        repaired = 0
        for case in flawed:
            history, _ = execute(case.task, initial_draft=case.draft)
            repaired += len(history) > 1 and history[-1].accepted
        print(f"Offline repair team: {repaired}/{len(flawed)} flawed hints revised and accepted")
        print("Separate offline check set")
        report(CHECK_CASES)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
