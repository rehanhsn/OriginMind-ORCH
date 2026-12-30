"""Eight new goals. Keep these labelled drafts out of profile fitting."""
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
