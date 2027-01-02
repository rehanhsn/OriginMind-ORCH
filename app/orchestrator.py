"""A bounded review loop. Every role can be replaced independently."""
from dataclasses import dataclass
from typing import Callable

from .critic import Review


@dataclass(frozen=True)
class Attempt:
    draft: str
    criticism: tuple[str, ...]
    failures: tuple[str, ...]
    review: Review | None = None

    @property
    def accepted(self) -> bool:
        return not self.criticism and not self.failures

    @property
    def issues(self):
        """Stable labels let us compare drafts even when the wording changes."""
        labels = {f.category for f in self.review.findings} if self.review else set(self.criticism)
        return labels.union(self.failures)


def best_verified(history):
    """Retain the earliest best local pass. A critic veto still blocks acceptance."""
    candidates = (a for a in history if not a.failures)
    return min(candidates, key=lambda a: (not a.accepted, len(a.issues)), default=None)


Worker = Callable[[str, str, tuple[str, ...]], str]
Check = Callable[[str, str], tuple[str, ...]]


def run(goal: str, worker: Worker, critic: Check, verify: Check,
        max_revisions: int = 2) -> list[Attempt]:
    """Entry point for a fixed team."""
    def round_trip(previous, feedback):
        draft = worker(goal, previous, feedback)
        return Attempt(draft, critic(goal, draft), verify(goal, draft))

    return run_rounds(goal, round_trip, max_revisions)


def run_rounds(goal: str, round_trip: Callable[[str, tuple[str, ...]], Attempt],
               max_revisions: int) -> list[Attempt]:
    """The first draft is free of the revision count. Keep every draft."""
    if max_revisions < 0 or not goal.strip():
        raise ValueError("Provide a goal and a nonnegative revision limit")
    history = []
    seen = set()
    previous = ""
    feedback: tuple[str, ...] = ()
    for _ in range(max_revisions + 1):
        attempt = round_trip(previous, feedback)
        history.append(attempt)
        if attempt.accepted or attempt.draft in seen:
            break
        seen.add(attempt.draft)
        previous = attempt.draft
        feedback = attempt.criticism + attempt.failures
    return history
