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
    """The first draft is free of the revision count. Keep every draft."""
    if max_revisions < 0 or not goal.strip():
        raise ValueError("Provide a goal and a nonnegative revision limit")
    history = []
    previous = ""
    feedback = ()
    for _ in range(max_revisions + 1):
        draft = worker(goal, previous, feedback)
        # The critic sees only the goal and draft. Always run the objective check.
        criticism = critic(goal, draft)
        failures = verify(goal, draft)
        attempt = Attempt(draft, criticism, failures)
        history.append(attempt)
        if attempt.accepted or (len(history) > 1 and draft == previous):
            break
        previous = draft
        feedback = criticism + failures
    return history
