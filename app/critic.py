"""Reviews for the English control-hint exercise. No model or network required."""
from dataclasses import dataclass
import re


CATEGORIES = ("key", "action", "contradiction", "ambiguity", "length")


@dataclass(frozen=True)
class Finding:
    category: str
    quote: str
    fix: str


@dataclass(frozen=True)
class Review:
    findings: tuple[Finding, ...] = ()
    alternative: str = ""

    @property
    def feedback(self):
        issues = tuple(f'[{f.category}] "{f.quote}" - {f.fix}' for f in self.findings)
        if self.alternative:
            return issues + (f"Consider this alternative: {self.alternative}",)
        return issues


def formats(task):
    return (f"Press {task.key} to {task.action}.", f"{task.key}: {task.action}")


def feasible_hints(task):
    """Challenge the verbose approach before asking the writer to spend tokens."""
    return tuple(text for text in formats(task) if len(text) <= task.max_chars)


def verify_hint(task, draft):
    """An independent, exact output contract shared by both providers."""
    failures = []
    if not re.search(rf"\b{re.escape(task.key)}\b", draft):
        failures.append(f"Use key {task.key}.")
    if len(draft) > task.max_chars:
        failures.append("Shorten the hint.")
    if draft not in formats(task):
        failures.append("Use exactly 'Press KEY to ACTION.' or 'KEY: ACTION'.")
    return tuple(failures)


def language_signals(task, draft):
    """Find visible warnings in the instruction without running a review."""
    action = re.escape(task.action)
    # Don't flag a word from the requested action itself, e.g. "avoid damage".
    instruction = re.sub(rf"(?:\bto |: ){action}[.!]?$", "", draft, flags=re.I)
    negation = re.search(r"\b(?:not|never|don['’]t|instead of|avoid|without)\b", instruction, re.I)
    ambiguity = re.search(r"\b(?:or|maybe|possibly|might|either|then)\b|\?", instruction, re.I)
    return negation, ambiguity


def review_hint(task, draft):
    """Offline rubric. Inspect meaning separately from the verifier's formatting rules."""
    findings = []
    action = re.escape(task.action)
    negation, ambiguity = language_signals(task, draft)
    commands = list(re.finditer(r"\b(?:press|tap|hit|use) +[A-Za-z0-9]+\b", draft, re.I))
    if len(commands) > 1:
        findings.append(Finding("contradiction", commands[1][0], "Remove the second command."))
    if negation:
        findings.append(Finding("contradiction", negation[0], f"State how to {task.action} directly."))
    if ambiguity:
        findings.append(Finding("ambiguity", ambiguity[0], "Give one definite instruction."))

    # A key may follow the action, e.g. "Move left with A."
    reversed_hint = re.fullmatch(rf"{action} (?:with|using|by pressing) ([A-Za-z0-9]+)[.!]?",
                                 draft, re.I)
    key = reversed_hint or re.match(r"(?:(?:Press|Tap|Hit|Use) )?([A-Za-z0-9]+)\b", draft, re.I)
    if not key or key[1] != task.key:
        findings.append(Finding("key", key[1] if key else draft, f"Use the exact key {task.key}."))
    if not reversed_hint and not re.search(rf"(?:\bto |: ){action}[.!]?$", draft, re.I):
        findings.append(Finding("action", draft, f"Explain the action '{task.action}'."))
    if len(draft) > task.max_chars:
        findings.append(Finding("length", draft, f"Use at most {task.max_chars} characters."))

    alternatives = feasible_hints(task)
    replacement = next((hint for hint in alternatives if hint != draft), "") if findings else ""
    return Review(tuple(findings), replacement)
