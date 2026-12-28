"""Separate local recovery lessons by observable conditions at run start."""
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
import sys

from .paths import MANIFEST_ROOT


ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = ("pyproject.toml", "requirements.txt", "poetry.lock", "uv.lock", "Pipfile.lock")


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def files(paths):
    entries = {}
    for path in paths:
        try:
            with path.open("rb") as stream:
                digest = hashlib.sha256()
                for chunk in iter(lambda: stream.read(65536), b""):
                    digest.update(chunk)
                entries[path.name] = digest.hexdigest()
        except FileNotFoundError:
            entries[path.name] = None
    return fingerprint(entries)


def capture(workers, manifest_root=MANIFEST_ROOT):
    """Hash a fixed set of local inputs. Never enumerate environment variables."""
    return {
        "runtime": fingerprint([sys.implementation.name, platform.python_version(),
                                sys.platform, platform.machine(), sqlite3.sqlite_version]),
        "workers": fingerprint(workers),
        "code": files((ROOT / __package__).glob("*.py")),
        "dependencies": files(manifest_root / name for name in MANIFESTS),
    }


def observe(db, profile, snapshot):
    """Keep only hashes and the last observed environment for each profile."""
    key = fingerprint(snapshot)
    db.execute("""CREATE TABLE IF NOT EXISTS environments (
        profile TEXT PRIMARY KEY, snapshot TEXT NOT NULL)""")
    previous = db.execute("SELECT snapshot FROM environments WHERE profile=?", (profile,)).fetchone()
    before = json.loads(previous[0]) if previous else {}
    changed = [name for name in snapshot if before and before.get(name) != snapshot[name]]
    # User profile names cannot contain a colon. Legacy lessons have no known environment.
    scope = f"{profile}:{key}"
    known = db.execute("SELECT 1 FROM lessons WHERE profile=? LIMIT 1", (scope,)).fetchone()
    db.execute("INSERT OR REPLACE INTO environments VALUES (?,?)",
               (profile, json.dumps(snapshot)))
    return scope, dict(changed=changed, first=not previous, known=bool(known))
