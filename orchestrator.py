"""A bounded review loop. Every role can be replaced independently."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Attempt:
    draft: str
    criticism: tuple[str, ...]
    failures: tuple[str, ...]

    @property
    def accepted(self):
        return not self.criticism and not self.failures


Worker = Callable[[str, str, tuple[str, ...]], str]
Check = Callable[[str, str], tuple[str, ...]]


def run(goal: str, worker: Worker, critic: Check, verify: Check,
        max_revisions: int = 2) -> list[Attempt]:
    """Phase 1 entry point for a fixed team."""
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
    previous = ""
    feedback = ()
    for _ in range(max_revisions + 1):
        attempt = round_trip(previous, feedback)
        history.append(attempt)
        if attempt.accepted or (len(history) > 1 and attempt.draft == previous):
            break
        previous = attempt.draft
        feedback = attempt.criticism + attempt.failures
    return history
