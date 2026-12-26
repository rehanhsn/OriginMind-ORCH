"""Recent verified recovery outcomes, kept separately for each local profile."""
import hashlib
import json
import re

from app.delegate import TOPICS


WINDOW = 5


def prepare(db, profile):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", profile):
        raise ValueError("Invalid learning profile name")
    db.execute("""CREATE TABLE IF NOT EXISTS lessons (
        id INTEGER PRIMARY KEY, profile TEXT, signature TEXT, passed INTEGER)""")
    db.execute("""CREATE INDEX IF NOT EXISTS recent_lessons
                  ON lessons(profile, signature, id)""")


def digest(fields):
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


def signature(row, result, strategy, workers):
    # Match the local action and symptom, never the whole brief or step ID.
    action = " ".join(row["action"].lower().split()).rstrip(".")
    fields = [1, action, row["route"]["strategy"], workers, result["exit_code"],
              sorted(result["failures"]), strategy]
    return digest(fields)


def related_context(row, result, strategy, workers):
    """Use only validated portfolio topics. Keep the exact signature unchanged."""
    route = row["route"]
    if route["domain"] != "portfolio":
        return None
    action = " ".join(row["action"].lower().split())
    topics = {digest(topic): topic for topic in TOPICS if topic in action}
    if not topics:
        return None
    family = digest([1, route["domain"], route["strategy"], workers,
                     result["exit_code"], sorted(result["failures"]), strategy])
    return family, topics


def prepare_transfer(db):
    db.execute("""CREATE TABLE IF NOT EXISTS lesson_topics (
        profile TEXT, signature TEXT, family TEXT, topics TEXT,
        PRIMARY KEY(profile, signature))""")
    db.execute("""CREATE INDEX IF NOT EXISTS related_lessons
                  ON lesson_topics(profile, family)""")


def record(db, profile, key, passed, context=None):
    db.execute("INSERT INTO lessons(profile, signature, passed) VALUES(?,?,?)",
               (profile, key, int(passed)))
    db.execute("""DELETE FROM lessons WHERE profile=? AND signature=? AND id NOT IN
                  (SELECT id FROM lessons WHERE profile=? AND signature=?
                   ORDER BY id DESC LIMIT ?)""", (profile, key, profile, key, WINDOW))
    if context:
        family, topics = context
        db.execute("INSERT OR IGNORE INTO lesson_topics VALUES(?,?,?,?)",
                   (profile, key, family, json.dumps(sorted(topics))))


def related_review(db, profile, context):
    family, topics = context
    rows = db.execute("""SELECT t.topics, l.passed FROM lesson_topics t
                         JOIN lessons l USING(profile, signature)
                         WHERE t.profile=? AND t.family=? ORDER BY l.id DESC""",
                      (profile, family))
    # Keep only the nearest distinct topic sets. Recency breaks similarity ties.
    best, outcomes, shared = 0, [], set()
    for stored, passed in rows:
        source = set(json.loads(stored))
        common = source.intersection(topics)
        similarity = len(common) / len(source.union(topics))
        if similarity == 1 or similarity < max(0.5, best):
            continue
        if similarity > best:
            best, outcomes, shared = similarity, [], set()
        if len(outcomes) < WINDOW:
            outcomes.append(passed)
            shared.update(topics[key] for key in common)
    if outcomes:
        return dict(trials=len(outcomes), passed=sum(outcomes), similarity=best,
                    shared=sorted(shared))


def trust(stats):
    """Gate ranking and reuse separately. Never infer a probability from a small sample."""
    related = "related" in stats
    evidence = stats.get("related", stats)
    n, wins = evidence["trials"], evidence["passed"]
    minimum = 3 if related else 2
    if not n:
        return "neutral", "No matching history."
    if 0 < wins < n:
        return "neutral", "Recent outcomes disagree."
    if n < minimum:
        return "neutral", f"Need {minimum} consistent outcomes."
    if related and evidence["similarity"] < 2 / 3:
        return "neutral", "Shared topics cover less than two thirds."
    if not wins:
        return "defer", "Consistent failures lower priority."
    if related:
        return "prefer", "Related successes support priority only."
    if n < 3:
        return "prefer", "Two exact passes support priority. Three allow reuse."
    return "reuse", "At least three exact passes with no recent failure."


def review(db, profile, key, context=None, *, confidence=False):
    count, wins = db.execute("""SELECT COUNT(*), COALESCE(SUM(passed), 0)
                                FROM lessons WHERE profile=? AND signature=?""",
                             (profile, key)).fetchone()
    # One result is too little evidence to change the order.
    rank = 0 if count < 2 else (2 * wins - count) / count
    stats = dict(trials=count, passed=wins, rank=rank)
    if not count and context:
        related = related_review(db, profile, context)
        if related:
            stats["related"] = related
            n = related["trials"]
            if n >= 2:
                stats["rank"] = 0.5 * related["similarity"] * (2 * related["passed"] - n) / n
    if confidence:
        verdict, reason = trust(stats)
        stats["trust"] = dict(verdict=verdict, reason=reason)
        if verdict == "neutral":
            stats["rank"] = 0
    return stats
