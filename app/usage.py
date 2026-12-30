"""Local limits for live runs. All amounts are integer billionths of a US dollar."""
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from threading import Lock
from uuid import uuid4

from .paths import DATA_DIR


class ModelError(RuntimeError):
    """A safe message for the CLI. Never include a prompt, response body or key."""


USD = 1_000_000_000
LEDGER = DATA_DIR / "usage.sqlite3"
active_run = ContextVar("active_run", default=None)
RESERVE = USD // 1000  # $0.001 per short Luna request, including a safety margin.


@dataclass(frozen=True)
class Budget:
    requests: int = 6
    run: int = USD // 100
    day: int = USD // 5
    month: int = 5 * USD


@dataclass(frozen=True)
class Usage:
    inputs: int
    outputs: int
    cached: int = 0
    written: int = 0

    @classmethod
    def parse(cls, data):
        if isinstance(data, dict):
            details = data.get("input_tokens_details", {})
            if isinstance(details, dict):
                values = (data.get("input_tokens"), data.get("output_tokens"),
                          details.get("cached_tokens", 0), details.get("cache_write_tokens", 0))
                if all(type(n) is int and n >= 0 for n in values):
                    if values[2] + values[3] <= values[0]:
                        return cls(*values)
        raise ModelError("Missing or invalid token usage. The request reservation remains.")

    @property
    def cost(self):
        # GPT-6 Luna, standard short context. Output already includes reasoning.
        uncached = self.inputs - self.cached - self.written
        return uncached * 100 + self.cached * 10 + self.written * 125 + self.outputs * 500


class Meter:
    """One per run. Concurrent runs share a SQLite ledger in this checkout."""
    def __init__(self, path=LEDGER, budget=Budget()):
        self.path = path
        self.budget = budget
        self.run_id = uuid4().hex
        self.requests = self.inputs = self.outputs = self.cost = 0
        self.pending = 0
        self._lock = Lock()
        # A delegation team can share this meter across worker threads.
        self._run = active_run.get()
        self._receipts = {}

    def reserve(self, role):
        # Serialize accounting only. The network call runs outside this lock.
        with self._lock:
            return self._reserve(role)

    def _reserve(self, role):
        if self.requests >= self.budget.requests:
            raise ModelError("API request limit reached.")
        if self.cost + self.pending + RESERVE > self.budget.run:
            raise ModelError("Run budget would be exceeded.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("""CREATE TABLE IF NOT EXISTS calls (
                    day TEXT, role TEXT, amount INTEGER, inputs INTEGER, outputs INTEGER,
                    cached INTEGER, written INTEGER, run_id TEXT)""")
                if "run_id" not in {col[1] for col in db.execute("PRAGMA table_info(calls)")}:
                    db.execute("ALTER TABLE calls ADD COLUMN run_id TEXT")
                today = datetime.now(timezone.utc).date().isoformat()
                for period, prefix, limit in (("Daily", today, self.budget.day),
                                              ("Monthly", today[:7], self.budget.month)):
                    spent, = db.execute("SELECT COALESCE(SUM(amount),0) FROM calls WHERE day LIKE ?",
                                        (prefix + "%",)).fetchone()
                    if spent + RESERVE > limit:
                        raise ModelError(f"{period} API budget would be exceeded.")
                ticket = db.execute("INSERT INTO calls(day,role,amount,run_id) VALUES (?,?,?,?)",
                                    (today, role, RESERVE, self.run_id)).lastrowid
        finally:
            db.close()
        self.requests += 1
        self.pending += RESERVE
        run = active_run.get() or self._run
        if run is not None:
            self._receipts[ticket] = run.reserve(role)
        return ticket

    def settle(self, ticket, usage):
        with self._lock:
            self._settle(ticket, usage)

    def _settle(self, ticket, usage):
        db = sqlite3.connect(self.path)
        try:
            with db:
                updated = db.execute("""UPDATE calls SET amount=?,inputs=?,outputs=?,cached=?,written=?
                                        WHERE rowid=? AND run_id=? AND inputs IS NULL""",
                                     (usage.cost, usage.inputs, usage.outputs,
                                      usage.cached, usage.written, ticket, self.run_id))
                if updated.rowcount != 1:
                    raise ModelError("Could not reconcile the API request.")
        finally:
            db.close()
        self.pending -= RESERVE
        self.inputs += usage.inputs
        self.outputs += usage.outputs
        self.cost += usage.cost
        receipt = self._receipts.pop(ticket, None)
        if receipt is not None:
            receipt.settle(usage)
        if usage.cost > RESERVE:
            raise ModelError("Usage exceeded the request estimate. Stopping this run.")

    def summary(self):
        summary = (f"API requests: {self.requests} | Input: {self.inputs} | Output: {self.outputs}"
                   f" | Estimated cost: ${self.cost / USD:.9f}")
        if self.pending:
            summary += f" | Unconfirmed usage reserved: ${self.pending / USD:.6f}"
        return summary
