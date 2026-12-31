"""Run 50 seeded faults on five pinned upstream modules. No network or installation."""
import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from field_cases import CASES, MODULES

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.project_cases import check
from app.project_routing import evaluate, report


def load_sources(folder):
    for line in Path(__file__).with_name("field-requirements.txt").read_text().splitlines():
        package, digest = line.split(" --hash=sha256:")
        project, version = package.replace("-", "_").split("==")
        wheel, = folder.glob(f"{project}-{version}-*.whl")
        data = wheel.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected wheel for {project}")
        with ZipFile(BytesIO(data)) as archive:
            files = {"subject/__init__.py": b"", "subject/target.py": archive.read(MODULES[project])}
            if project == "packaging":
                files["subject/_structures.py"] = archive.read("packaging/_structures.py")
        yield project, files


def scenario(files, row):
    name, before, after, expression, samples = row
    source = files["subject/target.py"].decode()
    node, = [item for item in ast.walk(ast.parse(source))
             if isinstance(item, ast.FunctionDef) and item.name == name]
    clean = ast.get_source_segment(source, node)
    if clean.count(before) != 1:
        raise ValueError(f"Expected one mutation site in {name}: {before}")
    broken = clean.replace(before, after)
    target = source.replace(clean, broken, 1)
    checks = [check("from subject.target import *",
                    f"self.assertEqual({expression.format(repr(value))}, {expected!r})")
              for value, expected in samples]
    tree = {**files, "subject/target.py": target.encode(), "test_visible.py": checks[0]}
    return tree, [("subject/target.py", broken, clean)], checks[1], checks[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheels", type=Path, help="Directory containing the five pinned wheels")
    parser.add_argument("--run", action="store_true", required=True, help="Execute trusted upstream code")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--controls", action="store_true",
                        help="Repeat each task with only a cosmetic edit and require rejection")
    args = parser.parse_args()
    results = []
    controls = []
    for project, files in load_sources(args.wheels):
        for row in CASES[project]:
            name = project + "." + row[0]
            tree, edits, probe, holdout = scenario(files, row)
            result = evaluate(name, tree, edits, holdout, probe=probe)
            results.append(result)
            if args.controls:
                path, broken, _ = edits[0]
                control = evaluate(name, tree, [(path, broken, broken + "\n")],
                                   holdout, probe=probe)
                controls.append(dict(case=name, status=control["results"]["adaptive"]["status"]))
            print(name, result["results"]["routed"]["status"],
                  result["results"]["adaptive"]["status"], file=sys.stderr, flush=True)
    data = report(results)
    if len({row["case"] for row in results}) != 50 or len(results) != 50:
        raise ValueError("Incomplete field run")
    data["controls"] = controls
    if args.controls and any(row["status"] != "blocked" for row in controls):
        raise ValueError("Cosmetic edits must not pass the challenge")
    print(json.dumps(data if args.json else data["summary"], indent=2))
    return int(data["summary"]["adaptive"]["verified"] != len(results))


if __name__ == "__main__":
    raise SystemExit(main())
