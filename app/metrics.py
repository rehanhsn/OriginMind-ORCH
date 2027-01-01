"""Measure one command without storing its arguments, prompts or responses."""
from contextlib import contextmanager
from dataclasses import dataclass, field
import json
import sys
from threading import Lock
from time import perf_counter_ns

from .usage import RESERVE, USD, Usage, active_run


def milliseconds(ns):
    return ns / 1_000_000


@dataclass
class Receipt:
    role: str
    start: int = field(default_factory=lambda: perf_counter_ns())
    usage: Usage | None = None
    duration: int = 0

    def settle(self, usage):
        self.duration = perf_counter_ns() - self.start
        self.usage = usage


def totals(receipts):
    confirmed = [r.usage for r in receipts if r.usage is not None]
    pending = len(receipts) - len(confirmed)
    inputs = sum(u.inputs for u in confirmed)
    outputs = sum(u.outputs for u in confirmed)
    return dict(api_calls=len(receipts), unconfirmed_calls=pending,
                input_tokens=inputs, cached_input_tokens=sum(u.cached for u in confirmed),
                cache_write_tokens=sum(u.written for u in confirmed),
                output_tokens=outputs, total_tokens=inputs + outputs,
                estimated_usd=sum(u.cost for u in confirmed) / USD,
                reserved_usd=pending * RESERVE / USD,
                settled_request_ms=milliseconds(sum(r.duration for r in receipts)))


class RunMetrics:
    def __init__(self):
        self.receipts = []
        self.stages = {}
        self.lock = Lock()

    def reserve(self, role):
        receipt = Receipt(role)
        with self.lock:
            self.receipts.append(receipt)
        return receipt

    def record(self, name, ns):
        with self.lock:
            calls, elapsed = self.stages.get(name, (0, 0))
            self.stages[name] = calls + 1, elapsed + ns

    def report(self, command, elapsed):
        roles = {}
        for receipt in self.receipts:
            roles.setdefault(receipt.role, []).append(receipt)
        return dict(command=command, elapsed_ms=milliseconds(elapsed), **totals(self.receipts),
                    roles={role: totals(group) for role, group in sorted(roles.items())},
                    stages={name: dict(calls=count, elapsed_ms=milliseconds(ns))
                            for name, (count, ns) in self.stages.items()})


def timed(name, action, *args, **kwargs):
    """Count real executions only, at the point where the work happens."""
    run = active_run.get()
    if run is None:
        return action(*args, **kwargs)
    start = perf_counter_ns()
    try:
        return action(*args, **kwargs)
    finally:
        run.record(name, perf_counter_ns() - start)


def display(data):
    lines = [
        f"{data['command']} | {data['elapsed_ms']:.3f} ms elapsed | API requests {data['api_calls']}",
        f"Tokens | {data['input_tokens']} input ({data['cached_input_tokens']} cached,"
        f" {data['cache_write_tokens']} cache writes) + {data['output_tokens']} output"
        f" = {data['total_tokens']} confirmed",
        f"Estimated API cost ${data['estimated_usd']:.9f} |"
        f" ${data['reserved_usd']:.9f} reserved | Unconfirmed requests {data['unconfirmed_calls']}",
    ]
    for role, row in data["roles"].items():
        lines.append(f"  {role} | Requests {row['api_calls']} | {row['total_tokens']} confirmed tokens"
                     f" | ${row['estimated_usd']:.9f} estimated | {row['settled_request_ms']:.3f} ms settled")
    for name, row in data["stages"].items():
        lines.append(f"  {name} | Runs {row['calls']} | {row['elapsed_ms']:.3f} ms")
    return "\n".join(lines)


@contextmanager
def collect(command):
    """Populate a fresh report on exit without writing to the caller's streams."""
    data = {}
    run = RunMetrics()
    token = active_run.set(run)
    start = perf_counter_ns()
    try:
        yield data
    finally:
        elapsed = perf_counter_ns() - start
        active_run.reset(token)
        data.update(run.report(command, elapsed))


@contextmanager
def measure(command, *, as_json=False):
    data = {}
    try:
        with collect(command) as data:
            yield
    finally:
        if data:
            print(json.dumps(data) if as_json else display(data), file=sys.stderr)
