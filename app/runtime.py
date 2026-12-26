"""Compare recovery predictions with observed results at attempt boundaries."""
from app.environment import fingerprint


def pattern(row, result, strategy):
    """Match the workflow and original symptom across tasks without storing their text."""
    route = row["route"]
    return fingerprint([route["domain"], route["strategy"], strategy,
                        result["exit_code"], sorted(result["failures"])])


def reconsider(history, attempts, key):
    for attempt in reversed(attempts):
        sample = attempt["runtime"]
        if sample["changed"]:
            # The current environment has its own history.
            break
        if sample["unexpected"] and sample["pattern"] == key:
            history["prior_trust"] = history["trust"]
            history["trust"] = dict(verdict="neutral", reason=(
                f"Unexpected result on {attempt['step']}. Reassess this failure without history."))
            history["rank"] = 0
            break


def measure(previous, current, elapsed_ms, outcome, history, key, original):
    changed = [name for name in current if previous.get(name) != current[name]]
    verdict = history["trust"]["verdict"] if history else None
    expected = {"prefer": "pass", "reuse": "pass", "defer": "fail"}.get(verdict)
    actual = "pass" if outcome["exit_code"] == 0 else "fail"
    unexpected = expected is not None and expected != actual
    diagnosis = None
    if unexpected and changed:
        diagnosis = "Conditions changed during the recovery interval."
    elif unexpected and actual == "pass":
        diagnosis = "Recovery succeeded despite earlier failures."
    elif unexpected:
        same = (outcome["exit_code"] == original["exit_code"]
                and sorted(outcome["failures"]) == sorted(original["failures"]))
        diagnosis = "Original failure persisted." if same else "Failure symptoms changed."
    return dict(elapsed_ms=elapsed_ms, changed=changed, expected=expected, actual=actual,
                unexpected=unexpected, diagnosis=diagnosis, pattern=key, withheld=bool(key and changed))
