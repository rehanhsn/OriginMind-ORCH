"""Replay a two-file OriginMind repair from local Git history, without switching branches."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.project_cases import check
from app.project_routing import evaluate, report


BEFORE = "241b16fe45afd6a1ff55fadf43d4e8eba121c563"
AFTER = "34496a4d3cc86378c05219568d674685335624c9"


def sources(commit, *paths):
    data = subprocess.check_output(["git", "archive", "--format=zip", commit, *paths], cwd=ROOT)
    with ZipFile(BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()
                if name.endswith((".py", ".json"))}


def replay():
    files = sources(BEFORE, "app", "examples", "tests/__init__.py", "tests/test_routing.py",
                    "tests/test_critic.py", "tests/test_team.py", "tests/test_benchmark.py",
                    "tests/test_models.py")
    imports = "from app.routing import category\nfrom app.team import Task"
    files["test_action.py"] = check(imports,
        """self.assertEqual(category(Task('F1', 'show or hide map'),
                                  'Tap F1 twice to show or hide map.'), 'other wording')""")
    holdout = check(imports,
        """self.assertEqual(category(Task('L', 'show or hide panel'),
                                  'Possibly press L to show or hide panel.'), 'conflicting language')""")
    fixes = sources(AFTER, "app/critic.py", "app/routing.py")
    edits = [(path, files[path].decode(), fixes[path].decode()) for path in sorted(fixes)]
    return report([evaluate("action-language", files, edits, holdout)])


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
