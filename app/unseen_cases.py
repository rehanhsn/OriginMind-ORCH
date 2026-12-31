"""New goals and contrast pairs. Keep all labelled drafts out of profile fitting."""
from .benchmark_cases import Case
from .team import Task


def probes(name, key, action, *drafts):
    """One familiar format for comparison, then three unfamiliar drafts."""
    task = Task(key, action, 48, max_revisions=1)
    yield Case(f"{name}-control", task, f"Press {key} to {action}.", True)
    for variant, text, correct in drafts:
        yield Case(f"{name}-{variant}", task, text, correct)


CASES = (
    *probes("map", "F1", "show or hide map",
            ("once", "Press F1 once to show or hide map.", True),
            ("missing", "Show or hide map with a shortcut.", False),
            ("repeat", "Tap F1 twice to show or hide map.", False)),
    *probes("panel", "F2", "pin panel",
            ("short", "Pin panel with F2.", True),
            ("question", "Could F2 pin panel?", False),
            ("hold", "Hold down F2 to pin panel.", False)),
    *probes("grid", "F3", "align grid",
            ("key", "F3 will align grid.", True),
            ("wrong", "To align grid, hit F5.", False),
            ("modifier", "Press F3 plus Alt to align grid.", False)),
    *probes("audio", "F4", "mute audio",
            ("direct", "Mute audio by pressing F4.", True),
            ("negation", "Mute audio without touching F4.", False),
            ("delay", "Wait a minute, press F4 to mute audio.", False)),
    *probes("start", "Home", "select first row",
            ("verb", "Hit Home to select first row.", True),
            ("action", "Move to the last row with Home.", False),
            ("second", "Press Home then End to select first row.", False)),
    *probes("end", "End", "select final row",
            ("plain", "End selects the final row.", True),
            ("uncertain", "End might select final row.", False),
            ("long", "Press End to select final row in the current table.", False)),
    *probes("note", "Insert", "add note",
            ("reversed", "Add note using Insert.", True),
            ("vague", "Add note from the toolbar.", False),
            ("extra", "Press Insert to add note and exit.", False)),
    *probes("clear", "Delete", "clear cell",
            ("label", "Clear cell (Delete).", True),
            ("choice", "Use Delete or Backspace to clear cell.", False),
            ("count", "Press Delete four times to clear cell.", False)),
)


def pair(name, key, action, valid, invalid, limit=48):
    task = Task(key, action, limit, max_revisions=1)
    yield Case(name + "-valid", task, valid, True)
    yield Case(name + "-invalid", task, invalid, False)


# The original nine pairs also replay the template rules used in v0.4.0.
PAIRS = (
    *pair("count", "F5", "refresh page",
          "Tap F5 once to refresh page.", "Tap F5 twice to refresh page."),
    *pair("certainty", "F6", "move focus",
          "To move focus, hit F6.", "To move focus, hit F6?"),
    *pair("modifier", "F7", "check spelling",
          "Check spelling using F7.", "Check spelling using Shift+F7."),
    *pair("case", "Esc", "dismiss alert",
          "Dismiss alert (Esc).", "Dismiss alert (ESC)."),
    *pair("negation", "F8", "pause playback",
          "F8 will pause playback.", "F8 will not pause playback."),
    *pair("object", "F9", "open file",
          "F9 opens the file.", "F9 opens the folder."),
    *pair("sequence", "F10", "show menu",
          "Show menu by pressing F10.", "Show menu by pressing F10 then X."),
    *pair("length", "F11", "zoom out",
          "Hit F11 to zoom out.", "Hit F11 once to zoom out.", 20),
    *pair("synonym", "F12", "save document",
          "Use F12 to store the document.", "Use F12 to discard the document."),
)


# Expected decisions are independent of the verifier's action vocabulary.
MEANING = (
    *pair("compact", "F1", "show or hide map",
          "F1: Show or hide map.", "F1: Show map."),
    *pair("toggle", "M", "show or hide map",
          "Toggle the map with M.", "Toggle the menu with M."),
    *pair("reload", "F5", "refresh page",
          "Tap F5 once to reload the page.", "Tap F5 twice to reload the page."),
    *pair("last", "End", "select final row",
          "End selects the last row.", "End selects the first row."),
    *pair("dismiss", "Esc", "dismiss alert",
          "Close the alert (Esc).", "Close the alert (ESC)."),
    *pair("store", "S", "save document",
          "To store the document, press S.", "To store the document, press Ctrl+S."),
    *pair("unlisted", "F10", "show menu",
          "Bring up the menu with F10.", "Hide the menu with F10."),
)
