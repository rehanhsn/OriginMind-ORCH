"""Recognize a small grammar of equivalent single-key hints during routing."""
import re


# Only these transitive commands allow a third-person verb and optional
# definite article. Never drop words from the requested action.
TRANSITIVE = {"add", "clear", "close", "delete", "hide", "mute", "open",
              "pin", "save", "select", "show", "toggle"}


def recognize(task, draft):
    """Return the matched construction, or None to defer to ordinary review."""
    if len(draft) > task.max_chars or not draft.isascii() or not draft.isprintable():
        return None
    # Match prose case-insensitively but keep the key literal, even for names
    # such as "End" that are also English words. Consume the entire sentence.
    key = rf"(?-i:{re.escape(task.key)})"
    action = re.escape(task.action)
    press = rf"(?:press|tap|hit|use) {key}(?: once)?"
    patterns = (
        ("key first", rf"{press} to {action}"),
        ("action first", rf"to {action}, {press}"),
        ("action with key", rf"{action} (?:with|using|by pressing) {key}"),
        ("key label", rf"{action} \({key}\)"),
        ("key will act", rf"{key} will {action}"),
    )
    for rule, pattern in patterns:
        if re.fullmatch(pattern + r"[.!]?", draft, re.ASCII | re.IGNORECASE):
            return rule

    verb, _, obj = task.action.partition(" ")
    if verb in TRANSITIVE and obj:
        article = "" if obj.split()[0] in {"a", "an", "the"} else "(?:the )?"
        statement = rf"{key} {verb}s {article}{re.escape(obj)}[.!]?"
        if re.fullmatch(statement, draft, re.ASCII | re.IGNORECASE):
            return "key performs action"
    return None
