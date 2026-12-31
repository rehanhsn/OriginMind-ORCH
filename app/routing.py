"""Select one supported offline workflow before doing any task work."""
import json
from pathlib import Path
import re

from .benchmark import STRATEGIES, self_check
from .confidence import estimate
from .critic import feasible_hints, language_signals, review_hint, verify_hint
from .delegate import TOPICS
from .delegation import normalize
from .meaning import verify_meaning
from .paths import CHECKOUT, DATA_DIR
from .team import offline_revision
from .wording import recognize


PROFILE = Path(__file__).with_name("routing_profile.json")
LOCAL_PROFILE = PROFILE if CHECKOUT else DATA_DIR / PROFILE.name
# Count the initial contribution, each review/check and any rewrite/recheck.
CEILING = {"A": 1, "B": 3, "C": 3, "D": 5}


def repair_plan(failures, files):
    """Choose before testing any edits. Failure count is a proxy for scope."""
    if failures == 0:
        return "keep", "The original suite passed."
    if files == 1:
        return "first", "Only one source file has a proposed edit."
    if failures > 1:
        return "together", "Several tests failed and edits span multiple files."
    return "search", "One failure may need only one of the proposed edits."


def load_profile():
    """Check the same on-disk evidence for both routing and diagnostics."""
    path = LOCAL_PROFILE if LOCAL_PROFILE.is_file() else PROFILE
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
        for group in ("standard", "literal gap", "conflicting language", "other wording"):
            row = profile[group]
            cases, wins = row["cases"], row["wins"]
            if (type(cases) is not int or cases < 1 or not isinstance(wins, dict)
                    or wins.keys() != STRATEGIES.keys()
                    or any(type(n) is not int or not 0 <= n <= cases for n in wins.values())):
                raise ValueError
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise ValueError("Invalid routing profile. Restore routing_profile.json or refresh "
                         "the training data with the routing_eval module.") from exc
    return profile


def hint_signal(task, draft):
    """Classify from the request and draft alone, before any agent runs."""
    if draft in feasible_hints(task):
        return "standard", "Matches a standard hint within the length limit."
    if len(draft) > task.max_chars:
        return "literal gap", f"Length {len(draft)} exceeds {task.max_chars} characters."
    if not re.search(rf"\b{re.escape(task.key)}\b", draft):
        return "literal gap", f"Missing the exact key {task.key}."
    if not re.search(rf"\b{re.escape(task.action)}\b", draft, re.I):
        return "literal gap", f"No literal match for the phrase '{task.action}'."
    negation, ambiguity = language_signals(task, draft)
    cue = negation or ambiguity
    if cue:
        return "conflicting language", f"Instruction contains the warning '{cue[0]}'."
    return "other wording", "Key and action present, but the wording is outside the standard formats."


def category(task, draft):
    return hint_signal(task, draft)[0]


class StepLimit(ValueError):
    """A plan exists, but the requested budget cannot cover it."""

    def __init__(self, plan):
        self.plan = plan
        super().__init__(f"{plan['group']} needs up to {plan['ceiling']} steps for "
                         f"{plan['label']}. Budget is {plan['budget']}")


def hint_plan(task, draft, *, max_steps=5, profile=None, templates=False, min_confidence=None):
    if not draft.strip() or not draft.isprintable() or len(draft) > 500:
        raise ValueError("Supply a visible single-line draft of at most 500 characters")
    if not feasible_hints(task):
        raise ValueError("Neither standard hint fits this length limit")
    if profile is None:
        profile = load_profile()
    if type(max_steps) is not int or not 1 <= max_steps <= 5:
        raise ValueError("Hint budget must be 1-5 steps")
    group, signal = hint_signal(task, draft)
    stats = profile[group]
    # Prefer the least work among the leaders. Never trade away a required
    # check just because a weaker strategy is affordable.
    best = max(stats["wins"].values())
    if best == 0:
        raise ValueError(f"No strategy succeeded in training for {group}")
    options = [s for s in STRATEGIES if stats["wins"][s] == best]
    profile_strategy = min(options, key=CEILING.get)
    # Keep the fitted groups and scores intact for comparison. Recognizing
    # a complete instruction is a routing rule, never a new training win.
    check = recognize if templates else verify_meaning
    match = None if group == "standard" else check(task, draft)
    selected = "A" if match else profile_strategy
    if match:
        reason = (f"Recognized {match}: one press of {task.key} to {task.action}. "
                  "Keep the original wording.")
    else:
        reason = (f"{signal} Group: {group} | {best}/{stats['cases']} successful training examples. "
                  f"Lowest step ceiling among leaders, up to {CEILING[selected]} steps.")
    if min_confidence is not None:
        if templates or not 0 <= min_confidence <= 1:
            raise ValueError("Use a confidence threshold from 0 to 1 with semantic routing")
        evidence = estimate(task, draft)
        # A low threshold must never admit an unrecognized instruction.
        if (evidence["group"] == "unrecognized" or evidence["samples"] < 5
                or evidence["probability"] < min_confidence):
            selected = "D"
            reason = "Insufficient evidence to keep the draft. Require critic and exact checks."
    plan = dict(domain="hint", strategy=selected, label=STRATEGIES[selected], group=group,
                signal=signal, training_cases=stats["cases"], leaders=options,
                ceiling=CEILING[selected], budget=max_steps, uses_verifier=selected == "D",
                profile_strategy=profile_strategy, wording_match=match, reason=reason,
                alternatives={s: dict(name=STRATEGIES[s], successes=stats["wins"][s],
                                      max_steps=CEILING[s]) for s in STRATEGIES})
    if min_confidence is not None:
        plan["confidence"] = dict(**evidence, threshold=min_confidence)
    if plan["ceiling"] > max_steps:
        raise StepLimit(plan)
    return plan


def run_hint(task, draft, strategy):
    """Execute only the selected hint strategy. Grading happens separately."""
    if strategy not in STRATEGIES:
        raise ValueError("Unknown review strategy")
    feedback = ()
    trace = ["draft"]
    if strategy == "B":
        feedback = self_check(task, draft)
        trace.append("self-review")
    elif strategy in ("C", "D"):
        feedback = review_hint(task, draft).feedback
        trace.append("critic")
    failures = ()
    if strategy == "D":
        failures = verify_hint(task, draft)
        feedback += failures
        trace.append("verify")
    if feedback:
        draft = offline_revision(task, draft)
        trace.append("rewrite")
        if strategy == "D":
            failures = verify_hint(task, draft)
            trace.append("recheck")
    return dict(answer=draft, delivered=not failures, steps=len(trace), trace=trace, feedback=feedback)


STAGES = ("contract", "execution", "code repair")
REQUESTS = {
    "contract": r"(check|verify|review) (the )?(api |interface )?contract",
    "execution": r"(run|execute) (the )?integration tests?|test (the )?(api|user service)",
    "code repair": r"(fix|repair) (the )?(python |client )?extractor",
}


def workflow(goal, *, workers=2, max_calls=12, prior=None, static_only=False):
    text = " ".join(goal.lower().split()).rstrip(".")
    if not text or not 1 <= workers <= 3 or not 1 <= max_calls <= 64:
        raise ValueError("Give a goal, 1-3 workers and a call limit of 1-64")
    topics = [topic for topic in TOPICS if topic in text]
    if topics:
        if prior and prior.get("kind") == "interface":
            raise ValueError("Use a separate project for a portfolio brief")
        # Fail closed on extra tasks that the scripted portfolio team would ignore.
        if not text.startswith("plan "):
            raise ValueError("Use 'Plan' followed by portfolio topics")
        parts = re.sub(r"^plan (?:a |the )?(?:student )?(?:portfolio (?:with )?)?", "", text)
        for topic in topics:
            parts = parts.replace(topic, "TOPIC")
        if not re.fullmatch(r"(?:an? )?TOPIC(?:(?:, |,? and )(?:an? )?TOPIC)*", parts):
            raise ValueError("Use 'Plan' followed by supported portfolio topics only")
        if (prior and prior.get("provider") == "offline"
                and normalize(prior["tree"]["objective"]) == normalize(goal)):
            return dict(domain="portfolio", strategy="reuse", max_calls=0,
                        reason="The previous offline brief matches the goal and audience.")
        solo = len(topics) == 1 or max_calls < 4
        mode = "solo" if solo else ("parallel" if workers > 1 else "sequential")
        reason = f"{len(topics)} portfolio topic(s), {max_calls} calls available. "
        reason += ("One topic or too few calls for two children and synthesis." if solo
                   else f"Independent assignments with {workers} available worker(s).")
        return dict(domain="portfolio", strategy=mode, reason=reason, workers=1 if solo else workers,
                    max_calls=1 if solo else max_calls)
    requested = next((s for s, pattern in REQUESTS.items() if re.fullmatch(pattern, text)), None)
    if not requested:
        raise ValueError("Unknown or mixed goal. Try 'Verify API contract', 'Test API', "
                         "'Repair client extractor', or 'Plan introduction and contact'.")
    if prior and prior.get("kind") != "interface":
        raise ValueError("Use a separate project for an interface")
    level = STAGES.index(requested)
    replay = False
    if prior and "execution" in prior:
        level = max(level, 1)
    if prior and "code_repair" in prior:
        level = 2
        replay = requested != "code repair"
    if static_only and level:
        raise ValueError("This goal or saved project requires execution. Static-only mode blocks it.")
    reason = ("Check declarations without starting a server.",
              "Run the HTTP and SQLite suite after contract checks.",
              "Verify the extractor after contract and runtime checks.")[level]
    if requested != STAGES[level]:
        reason += " The saved revision requires these additional checks."
    return dict(domain="interface", strategy=STAGES[level], reason=reason, workers=workers,
                replay=replay)
