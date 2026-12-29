"""Read a bounded local Python tree and run trusted tests on disposable copies."""
import ast
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory


SKIP = {"venv", "node_modules", "build", "dist", "__pycache__", "site-packages"}
MANIFESTS = {"requirements.txt", "pyproject.toml", "setup.cfg", "Pipfile", "poetry.lock", "uv.lock"}
LIMIT = 1024 * 1024


def linked(info):
    return (stat.S_ISLNK(info.st_mode) or
            bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def snapshot(root):
    """Only accept regular files. A skipped entry is never an editable path."""
    if not root.is_dir() or linked(root.lstat()):
        raise ValueError("Choose an existing project directory without a link")
    files = {}
    size = 0

    def visit(folder):
        nonlocal size
        if len(folder.relative_to(root).parts) > 24:
            raise ValueError("Project nesting exceeds 24 levels")
        for path in sorted(folder.iterdir()):
            name = path.name.lower()
            if name.startswith(".") or name in SKIP:
                continue
            info = path.lstat()
            if linked(info):
                raise ValueError("Remove links and junctions from the selected project")
            if stat.S_ISDIR(info.st_mode):
                visit(path)
            elif stat.S_ISREG(info.st_mode) and path.suffix in (".py", ".json"):
                if path.suffix == ".json" and any(s in name for s in ("secret", "credential", "token")):
                    continue
                size += info.st_size
                if len(files) >= 1000 or info.st_size > LIMIT or size > 16 * LIMIT:
                    raise ValueError("Project exceeds the file or size limit")
                files[path.relative_to(root).as_posix()] = path.read_bytes()

    visit(root)
    return files


def test_file(name):
    path = Path(name)
    return (any(p.lower() in ("test", "tests") for p in path.parts)
            or path.stem.lower().startswith("test") or path.stem.lower().endswith("_test")
            or path.name == "conftest.py")


def discovery_issues(files):
    """Predict gaps in the two unittest discovery roots without importing code."""
    issues = []
    seen = {}
    for name in files:
        path = Path(name)
        if path.suffix != ".py" or not path.name.startswith("test"):
            continue
        parts = path.with_suffix("").parts
        if parts[0] == "tests" and len(parts) > 1 and "tests/__init__.py" not in files:
            parts = parts[1:]
        if not all(part.isidentifier() for part in parts):
            issues.append(f"{name} needs importable Python names for its file and folders")
            continue
        for folder in path.parents:
            if folder == Path(".") or folder == Path("tests"):
                break
            init = (folder / "__init__.py").as_posix()
            if init not in files:
                issues.append(f"{name} needs {init} for unittest discovery")
                break
        if parts in seen:
            issues.append(f"Rename {name} or {seen[parts]} to avoid duplicate test module names")
        seen[parts] = name
    return issues


class DiscoveryError(ValueError):
    """The test inventory cannot support a reliable verdict."""


def inspect_project(goal, root):
    files = snapshot(root)
    sources = [name for name in files if name.endswith(".py")]
    start = "root + tests/" if (root / "tests").is_dir() else "root"
    tests = [name for name in sources if Path(name).name.startswith("test")]
    modules = set()
    local = set()
    for name in sources:
        parts = Path(name).with_suffix("").parts
        local.add(parts[1] if parts[0] == "src" and len(parts) > 1 else parts[0])
        tree = ast.parse(files[name], filename=name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(item.name.split(".")[0] for item in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                modules.add(node.module.split(".")[0])
    return files, dict(sources=sources, tests=tests, discovery=start,
                       discovery_issues=discovery_issues(files),
                       manifests=sorted(p.name for p in root.iterdir() if p.name in MANIFESTS),
                       external_imports=sorted(modules - local - sys.stdlib_module_names))


def run_tests(goal, files, timeout, watch=None):
    """The cwd and environment are isolated for hygiene. Use trusted code only."""
    with TemporaryDirectory() as folder:
        base = Path(folder)
        work = base / "project"
        work.mkdir()
        for name, data in files.items():
            if Path(name).anchor or ".." in Path(name).parts or "\\" in name or ":" in name:
                raise ValueError("Unsafe staging path")
            path = work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        report = base / "results.json"
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
        env.update(TEMP=folder, TMP=folder, TMPDIR=folder, HOME=folder, USERPROFILE=folder)
        driver = Path(__file__).with_name("project_tests.py").resolve()
        command = [sys.executable, "-I", "-S", "-B", str(driver), str(report)]
        if watch:
            command.append(json.dumps(watch))
        proc = subprocess.run(command,
                              cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=timeout)
        if proc.returncode or not report.is_file() or report.stat().st_size > LIMIT:
            raise ValueError("Test runner failed to produce a bounded report")
        if snapshot(work) != files:
            raise ValueError("Tests modified staged Python or JSON files")
        result = json.loads(report.read_text(encoding="utf8"))
        exercised = set(result.pop("modules"))
        if not result["ids"] or len(result["ids"]) <= len(result["skipped"]):
            raise DiscoveryError("No active unittest tests ran. Add a non-skipped TestCase in test*.py")
        if result["passed"]:
            # A package load_tests hook can silently exclude an entire module.
            # Allow helper files without conventional test definitions.
            for name in files:
                if name in exercised or not name.endswith(".py") or not Path(name).name.startswith("test"):
                    continue
                tree = ast.parse(files[name], filename=name)
                if any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                       and node.name.startswith("test") for node in ast.walk(tree)):
                    raise DiscoveryError(f"No unittest case ran from {name}. Check TestCase and load_tests")
        return result
