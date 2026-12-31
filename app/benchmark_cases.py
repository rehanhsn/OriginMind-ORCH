"""Paired hint tasks. Only the evaluator reads labels or the answer set."""
from dataclasses import dataclass

from .meaning import verify_meaning
from .team import Task


@dataclass(frozen=True)
class Case:
    name: str
    task: Task
    draft: str
    correct: bool

    def grade(self, answer):
        """Score a known fixture or a generated answer, independent of the critic."""
        if answer == self.draft:
            return self.correct
        # Generated text has no human label. Score its meaning separately
        # from the exact-format contract that can veto delivery.
        return verify_meaning(self.task, answer) is not None


# Each row simulates one kind of first draft. The two paraphrases are valid
# English answers in our grading policy even though the product may reformat them.
PATTERNS = (
    ("full", "Press {key} to {action}.", True),
    ("compact", "{key}: {action}", True),
    ("tap", "Tap {key} to {action}.", True),
    ("reversed", "To {action}, press {key}.", True),
    ("missing", "Press {key}.", False),
    ("wrong-key", "Press Z to {action}.", False),
    ("wrong-action", "Press {key} to surrender.", False),
    ("negated", "Do not press {key} to {action}.", False),
    ("extra-key", "Press {key} or Z to {action}.", False),
    ("extra-step", "Press {key} twice to {action}.", False),
    ("uncertain", "Maybe press {key} to {action}.", False),
    ("too-long", "Press {key} to {action}.", False),
)

ACTIONS = ("scan area", "toggle light", "swap gear", "zoom in", "drop item",
           "show stats", "exit vehicle", "pick up", "ring bell", "mark target",
           "open journal", "switch view")


def make_cases():
    cases = []
    for offset, key in enumerate("FGHPV"):
        for index, (kind, template, valid) in enumerate(PATTERNS):
            action = ACTIONS[(index + offset) % len(ACTIONS)]
            limit = len(f"{key}: {action}") if kind == "too-long" else 44
            task = Task(key, action, limit, max_revisions=1)
            draft = template.format(key=key, action=action)
            cases.append(Case(f"{kind}-{key}", task, draft, valid))
    return tuple(cases)


CASES = make_cases()
