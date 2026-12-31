"""Verify the meaning of a single-key hint using a bounded action vocabulary."""
from dataclasses import replace
import re

from .wording import recognize


# Whole actions are interchangeable in these tasks. A verb alone is never
# enough evidence, e.g. "store credentials" need not mean "save credentials".
ACTION_GROUPS = (
    ("save document", "save the document", "store document", "store the document"),
    ("refresh page", "refresh the page", "reload page", "reload the page"),
    ("show or hide map", "show or hide the map", "toggle map", "toggle the map"),
    ("select final row", "select the final row", "select last row", "select the last row"),
    ("dismiss alert", "dismiss the alert", "close alert", "close the alert"),
)


def verify_meaning(task, draft):
    """Explain a complete match. None means the draft still needs review."""
    if len(draft) > task.max_chars or not draft.isascii() or not draft.isprintable():
        return None
    # Only compare the prose case-insensitively. Keep the key literal.
    prefix = task.key + ": "
    label = draft[len(prefix):] if draft.startswith(prefix) else ""
    equivalents = next((group for group in ACTION_GROUPS if task.action in group), (task.action,))
    for action in equivalents:
        if label and re.fullmatch(re.escape(action) + r"[.!]?", label, re.IGNORECASE):
            form = "compact label"
        else:
            candidate = task if action == task.action else replace(task, action=action)
            form = recognize(candidate, draft)
        if form:
            if action == task.action:
                return form
            return f"{form} ('{action}' means '{task.action}')"
    return None
