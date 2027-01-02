"""Read-only release checks for Markdown and HTML installation instructions."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

from originmind import Orchestrator


VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"


def published_version(changelog: Path) -> str:
    """Use the first stable release heading. Fail closed on a broken tag."""
    for line in changelog.read_text(encoding="utf-8-sig").splitlines():
        if re.match(r"^## \[[0-9]", line):
            match = re.fullmatch(rf"## \[({VERSION})\]\(https://[^()\s]+/releases/tag/v\1\)", line.strip())
            if not match:
                raise ValueError(f"{changelog}: expected a release heading and matching vX.Y.Z tag")
            return match[1]
    raise ValueError(f"{changelog}: missing published release")


class CodeBlocks(HTMLParser):
    """Keep the line of each code element, including text nested in spans."""

    def __init__(self):
        super().__init__()
        self.blocks = []
        self.start = None

    def handle_starttag(self, tag, attrs):
        if tag == "code":
            self.start = self.getpos()[0]
            self.parts = []

    def handle_data(self, data):
        if self.start is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "code" and self.start is not None:
            self.blocks.append((self.start, "".join(self.parts)))
            self.start = None


def commands(path: Path, package: str):
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".html":
        parser = CodeBlocks()
        parser.feed(text)
        parser.close()
        blocks = parser.blocks
    else:
        blocks = [(1, text)]
    target = re.compile(rf"\bpip3?\s+install\s+{re.escape(package)}(?![\w.-])", re.I)
    for start, block in blocks:
        for number, line in enumerate(block.splitlines(), start):
            if target.search(line):
                yield number, line.strip()


def review(team: Orchestrator, package: str, version: str, original: str) -> dict:
    prefix = f"python -m pip install {package}=="

    def worker(task, previous, feedback):
        return prefix + version if feedback else original

    def critic(task, draft):
        if re.fullmatch(re.escape(prefix) + VERSION, draft):
            return ()
        return ("Use one python -m pip command with an exact X.Y.Z pin.",)

    def verifier(task, draft):
        if draft.partition("==")[2] == version:
            return ()
        return (f"Expected the published version {version}.",)

    result = team.review(f"Check the install command for {package}",
                         worker=worker, critic=critic, verifier=verifier)
    history = result.attempts
    if not history or history[0].draft != original:
        return {"ok": False, "issues": ["Missing review of the original command."], "suggestion": None}
    first, last = history[0], history[-1]
    answer = result.verified_answer
    accepted = result.status == "accepted" and last.accepted and last.draft == answer
    # A verified correction can help the reader, but CI grades the original.
    return {
        "ok": accepted and first.accepted and original == answer,
        "issues": [*first.criticism, *first.failures],
        "suggestion": answer if accepted and answer != original else None,
    }


def audit(package: str, version: str, paths: list[Path]) -> list[dict]:
    team = Orchestrator(max_revisions=1, static_only=True)
    rows = []
    for path in paths:
        found = False
        for number, line in commands(path, package):
            found = True
            rows.append(dict(file=str(path), line=number, **review(team, package, version, line)))
        if not found:
            rows.append(dict(file=str(path), line=None, ok=False, suggestion=None,
                             issues=[f"No direct pip install command for {package}."]))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--package", required=True)
    parser.add_argument("--changelog", type=Path, default=Path("CHANGELOG.md"))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9_.-]*[a-zA-Z0-9])?", args.package):
        parser.error("Provide a Python distribution name.")
    try:
        version = published_version(args.changelog)
        rows = audit(args.package, version, args.files)
    except (OSError, ValueError) as exc:
        print(f"release-check: {exc}", file=sys.stderr)
        return 2

    passed = all(row["ok"] for row in rows)
    if args.json:
        print(json.dumps(dict(package=args.package, version=version, passed=passed, checks=rows)))
    else:
        print(f"{args.package} {version}")
        for row in rows:
            location = row["file"] + (f':{row["line"]}' if row["line"] else "")
            message = "OK" if row["ok"] else " ".join(row["issues"]) or "Unverified command."
            print(f"{location}  {message}")
            if row["suggestion"]:
                print("  Suggested command:", row["suggestion"])
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
