"""Recent verified recovery outcomes, kept separately for each local profile."""
import hashlib
import json
import re


WINDOW = 5


def prepare(db, profile):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", profile):
        raise ValueError("Invalid learning profile name")
    db.execute("""CREATE TABLE IF NOT EXISTS lessons (
        id INTEGER PRIMARY KEY, profile TEXT, signature TEXT, passed INTEGER)""")
    db.execute("""CREATE INDEX IF NOT EXISTS recent_lessons
                  ON lessons(profile, signature, id)""")


def signature(row, result, strategy, workers):
    # Match the local action and symptom, never the whole brief or step ID.
    action = " ".join(row["action"].lower().split()).rstrip(".")
    fields = [1, action, row["route"]["strategy"], workers, result["exit_code"],
              sorted(result["failures"]), strategy]
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


def record(db, profile, key, passed):
    db.execute("INSERT INTO lessons(profile, signature, passed) VALUES(?,?,?)",
               (profile, key, int(passed)))
    db.execute("""DELETE FROM lessons WHERE profile=? AND signature=? AND id NOT IN
                  (SELECT id FROM lessons WHERE profile=? AND signature=?
                   ORDER BY id DESC LIMIT ?)""", (profile, key, profile, key, WINDOW))


def review(db, profile, key):
    count, wins = db.execute("""SELECT COUNT(*), COALESCE(SUM(passed), 0)
                                FROM lessons WHERE profile=? AND signature=?""",
                             (profile, key)).fetchone()
    # One result is too little evidence to change the order.
    rank = 0 if count < 2 else (2 * wins - count) / count
    return dict(trials=count, passed=wins, rank=rank)
