"""Local project revisions. Run this module to inspect saved work offline."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys

from app.delegation import normalize
from app.code_repair import verify_code
from app.execution import verify_execution
from app.integration import checked_spec


DATABASE = Path(__file__).resolve().parents[1] / ".originmind" / "projects.sqlite3"
AUDIENCES = ("general", "recruiters", "classmates")


def contributions(node):
    yield node
    for child in node["children"]:
        yield from contributions(child)


class Workspace:
    def __init__(self, name, path=None, *, inspect_only=False):
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
            raise ValueError("Use 1-64 letters, digits, underscores or hyphens for the project")
        self.name = name
        self.path = path or DATABASE
        self.inspect_only = inspect_only
        if inspect_only:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS revisions (
                project TEXT, version INTEGER, audience TEXT, provider TEXT,
                goal TEXT, result TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (project, version))""")

    def history(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(
                """SELECT version, created, audience, provider, goal FROM revisions
                   WHERE project=? ORDER BY version""", (self.name,))]

    def read(self, version=None):
        if self.inspect_only and not self.path.exists():
            return 0, "general", None
        target = self.path.resolve().as_uri() + "?mode=ro" if self.inspect_only else self.path
        with closing(sqlite3.connect(target, uri=self.inspect_only)) as db:
            row = db.execute("""SELECT version, audience, result FROM revisions
                WHERE project=? AND (? IS NULL OR version=?) ORDER BY version DESC LIMIT 1""",
                             (self.name, version, version)).fetchone()
        if row is None:
            if version is not None:
                raise ValueError("Unknown project revision")
            return 0, "general", None
        return row[0], row[1], json.loads(row[2])

    def publish(self, base, audience, result):
        """Commit all artifacts together only if no other run has published first."""
        if self.inspect_only:
            raise ValueError("Inspection does not publish revisions")
        if "execution" in result:
            verify_execution(result)
        elif result.get("kind") == "interface":
            checked_spec(result)
        if "code_repair" in result:
            if "execution" not in result:
                raise ValueError("Generated code needs execution evidence")
            verify_code(result)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            current, = db.execute("SELECT COALESCE(MAX(version),0) FROM revisions WHERE project=?",
                                  (self.name,)).fetchone()
            if current != base:
                raise ValueError(f"Project advanced from v{base} to v{current}. "
                                 "Inspect the latest revision before rerunning.")
            if current:
                prior, = db.execute("SELECT result FROM revisions WHERE project=? AND version=?",
                                    (self.name, current)).fetchone()
                previous = json.loads(prior)
                if "code_repair" in previous and "code_repair" not in result:
                    raise ValueError("This project requires source verification")
                if "execution" in previous and "execution" not in result:
                    raise ValueError("This project requires execution tests")
                if previous.get("kind") != result.get("kind"):
                    raise ValueError("Use separate project names for briefs and interfaces")
            db.execute("""INSERT INTO revisions(project,version,audience,provider,goal,result)
                          VALUES(?,?,?,?,?,?)""",
                       (self.name, base + 1, audience, result["provider"],
                        result["tree"]["objective"], json.dumps(result)))
        return base + 1


class Memory:
    """A read-only view of the previous run, indexed by assignment."""
    def __init__(self, workspace, audience=None):
        self.version, previous, result = workspace.read()
        if result and result.get("kind") == "interface":
            raise ValueError("Use integrate.py for an interface project")
        self.audience = audience or previous
        self.provider = result["provider"] if result else None
        self.artifacts = {}
        if result and self.audience == previous:
            for node in contributions(result["tree"]):
                key = normalize(node["objective"])
                # Two authors can independently tackle the same assignment.
                # Do not silently pick a winner for a future run.
                self.artifacts[key] = None if key in self.artifacts else node

    def context(self, goal):
        node = self.artifacts.get(normalize(goal))
        data = {"audience": self.audience}
        if node:
            data.update(previous_answer=node["answer"], author=node["role"])
        return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--history", action="store_true")
    mode.add_argument("--version", type=int)
    parser.add_argument("--artifact", help="Print one contribution using its agent ID")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        project = Workspace(args.project)
        if args.history:
            if args.artifact:
                raise ValueError("Select an artifact from a single revision")
            rows = project.history()
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                for row in rows:
                    print(f"v{row['version']} | {row['created']} UTC | {row['audience']} | "
                          f"{row['provider']} | {row['goal']}")
            return 0
        version, audience, result = project.read(args.version)
        if not result:
            raise ValueError("No saved revisions for this project")
        if args.artifact:
            node = next((item for item in contributions(result["tree"])
                         if item["id"] == args.artifact), None)
            if node is None:
                raise ValueError("Unknown artifact in this revision")
            print(json.dumps(node, indent=2) if args.json else node["answer"])
            return 0
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            detail = ("Verified interface" if result.get("kind") == "interface"
                      else f"Audience: {audience}")
            print(f"{args.project} v{version} | {detail}")
            if "execution" in result:
                report = result["execution"]
                print(f"Execution: {report['status']} | Test runs: {len(report['runs'])}")
            if "code_repair" in result:
                print(result["code_repair"]["source"])
            for node in contributions(result["tree"]):
                print(f"\n{node['role']} | {node['id']}\n{node['objective']}\n{node['answer']}")
        return 0
    except ValueError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    except (sqlite3.Error, OSError):
        print("Project storage unavailable.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
