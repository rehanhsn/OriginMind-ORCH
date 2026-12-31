"""Generate the browser replay from the same experiments as the CLI."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.unseen import evaluate, PAIRS
from app.meaning import ACTION_GROUPS
from app.wording import TRANSITIVE


def build():
    cases = {row["name"]: row for row in evaluate(pairs=True)["cases"]}
    data = {}
    for case in PAIRS:
        name, variant = case.name.rsplit("-", 1)
        task = case.task
        row = cases[case.name]
        actions = next((g for g in ACTION_GROUPS if task.action in g), (task.action,))
        pair = data.setdefault(name, dict(key=task.key, action=task.action,
                                          limit=task.max_chars,
                                          actions={a: a.split()[0] in TRANSITIVE for a in actions}))
        pair[variant] = dict(draft=case.draft, match=row["plan"]["wording_match"],
                             **row["routed"])
    return "const experiments = " + json.dumps(data, indent=2) + ";\n"


if __name__ == "__main__":
    (ROOT / "assets/js/content/experiments.js").write_text(build(), encoding="utf-8")
