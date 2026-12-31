"""Generate the browser replay from the same experiments as the CLI."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.unseen import evaluate, PAIRS
from app.wording import TRANSITIVE


def build():
    # The public lab replays the installed v0.4.0 package.
    cases = {row["name"]: row for row in evaluate(pairs=True, templates=True)["cases"]}
    data = {}
    for case in PAIRS:
        name, variant = case.name.rsplit("-", 1)
        task = case.task
        row = cases[case.name]
        verb = task.action.split()[0]
        pair = data.setdefault(name, dict(key=task.key, action=task.action,
                                          limit=task.max_chars, statement=verb in TRANSITIVE))
        pair[variant] = dict(draft=case.draft, match=row["plan"]["wording_match"],
                             **row["routed"])
    return "const experiments = " + json.dumps(data, indent=2) + ";\n"


if __name__ == "__main__":
    (ROOT / "assets/js/content/experiments.js").write_text(build(), encoding="utf-8")
