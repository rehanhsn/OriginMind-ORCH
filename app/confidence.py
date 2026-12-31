"""Estimate the chance a draft can be kept, using disjoint calibration examples."""
from functools import lru_cache

from .benchmark_cases import Case
from .critic import formats
from .meaning import verify_meaning
from .team import Task
from .wording import recognize


# These goals use different keys from training and the paired evaluations.
# Labels answer "Is this already correct?", never "Which route should win?"
def examples():
    actions = (
        ("save document", "store the document"),
        ("refresh page", "reload page"),
        ("show or hide map", "toggle map"),
        ("dismiss alert", "close the alert"),
        ("select final row", "select last row"),
    )
    for i, (action, alias) in enumerate(actions, 1):
        key = f"K{i}"
        task = Task(key, action, 60)
        for name, text, valid in (
            ("standard", f"Press {key} to {action}.", True),
            ("template", f"Tap {key} once to {action}.", True),
            ("equivalent", f"Use {key} to {alias}.", True),
            ("other", f"Hit {key} once and you will {action}.", True),
            ("repeat", f"Press {key} twice to {action}.", False),
            ("wrong", f"Press X to {alias}.", False),
            ("maybe", f"Maybe press {key} to {action}.", False),
        ):
            yield Case(f"{name}-{key}", task, text, valid)


def bucket(task, draft):
    if len(draft) <= task.max_chars and draft in formats(task):
        return "standard"
    if recognize(task, draft):
        return "template"
    if verify_meaning(task, draft):
        return "equivalent"
    return "unrecognized"


@lru_cache(maxsize=1)
def calibration():
    counts = {}
    for case in examples():
        group = bucket(case.task, case.draft)
        valid, total = counts.get(group, (0, 0))
        counts[group] = valid + int(case.correct), total + 1
    return counts


def estimate(task, draft):
    group = bucket(task, draft)
    valid, total = calibration().get(group, (0, 0))
    # Add one success and one failure to avoid claiming certainty on tiny samples.
    return dict(group=group, valid=valid, samples=total, probability=(valid + 1) / (total + 2))


def score(observations):
    """Brier score and weighted absolute calibration error on independent labels."""
    groups = {}
    errors = []
    for prediction, valid in observations:
        p = prediction["probability"]
        errors.append((p - valid) ** 2)
        row = groups.setdefault(prediction["group"], dict(probability=p, count=0, correct=0))
        row["count"] += 1
        row["correct"] += int(valid)
    if not errors:
        raise ValueError("Calibration needs at least one labelled draft")
    gap = sum(abs(row["correct"] - row["count"] * row["probability"]) for row in groups.values())
    return dict(samples=len(errors), brier=sum(errors) / len(errors),
                calibration_error=gap / len(errors), groups=groups)
