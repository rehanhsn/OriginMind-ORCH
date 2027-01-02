"""Compare model drafts on the same short tasks. Run grading controls offline by default."""
import argparse
from dataclasses import dataclass
import json
from time import perf_counter_ns

from .providers import LiveError, LiveLimits, LiveSession
from .usage import Meter, RESERVE, USD


@dataclass(frozen=True)
class Case:
    prompt: str
    expected: str
    reference: str
    near_miss: str

    def grade(self, draft):
        return draft.strip() == self.expected


CASES = {
    "stock": Case("A warehouse has 17 units, with 6 reserved. Can it fill an order for 12 "
                  "more units? Reply with only FILL or HOLD.", "HOLD", " HOLD\n", "FILL"),
    "deadline": Case("Orders received before 16:00 ship today. An order arrives at 16:00. "
                     "Reply with only TODAY or NEXT.", "NEXT", "NEXT", "TODAY"),
    "queue": Case("Process urgent tickets before normal tickets, then oldest first. "
                  "A is normal from 08:00, B urgent from 10:00, C urgent from 09:00. "
                  "Reply with only the first ticket ID.", "C", "C\n", "B"),
}
PROVIDERS = ("openai", "anthropic")
CONTROLS = ("reference", "near_miss")


def _snapshot(meter):
    return meter.requests, meter.inputs, meter.outputs, meter.cost, meter.pending


def _attempt(session, case):
    """Preserve charges and latency even if the call never produced a usable answer."""
    before = _snapshot(session.meter)
    start = perf_counter_ns()
    error = None
    correct = None
    try:
        draft = session.write(case.prompt, "", ())
        correct = case.grade(draft)
    except LiveError as exc:
        error = exc
    elapsed = (perf_counter_ns() - start) / 1_000_000
    calls, inputs, outputs, cost, reserved = (
        end - initial for end, initial in zip(_snapshot(session.meter), before))
    return dict(correct=correct, elapsed_ms=elapsed, api_calls=calls,
                input_tokens=inputs, output_tokens=outputs, estimated_usd=cost / USD,
                reserved_usd=reserved / USD), error


def _summary(name, rows, live):
    paired = [row["results"][name] for row in rows if row["paired"]]
    all_calls = [row["results"][name] for row in rows if name in row["results"]]
    correct = sum(result["correct"] for result in paired)
    data = dict(correct=correct, paired=len(paired),
                accuracy=correct / len(paired) if paired else None)
    if live:
        for key in ("api_calls", "input_tokens", "output_tokens", "estimated_usd", "reserved_usd"):
            total = sum(result[key] for result in all_calls)
            data[key] = round(total, 9) if key.endswith("_usd") else total
        data["mean_ms"] = sum(r["elapsed_ms"] for r in paired) / len(paired) if paired else None
    return data


def compare(*, case=None, live=False, limits=LiveLimits(), static_only=False):
    if type(live) is not bool or not isinstance(limits, LiveLimits):
        raise TypeError("Use a boolean live flag and LiveLimits settings")
    if case is not None and (not isinstance(case, str) or case not in CASES):
        raise ValueError("Unknown comparison case")
    if live and static_only:
        raise ValueError("Static-only mode blocks live providers")
    cases = CASES if case is None else {case: CASES[case]}
    names = PROVIDERS if live else CONTROLS
    rows = []
    report = dict(mode="live" if live else "offline controls", status="completed",
                  tasks=len(cases), rows=rows)
    sessions = {}
    try:
        if live:
            # Check the whole configured comparison before spending on the first half.
            budget = limits.budget()
            ceiling = len(cases) * len(names) * (limits.max_retries + 1)
            if ceiling > budget.requests or ceiling * RESERVE > budget.run:
                raise LiveError("worker", None, "budget",
                                f"Allow {ceiling} requests and ${ceiling * RESERVE / USD:.3f} "
                                "for both providers including configured retries.")
            meter = Meter(budget=budget)
            for name in names:
                session = LiveSession({"worker": name}, limits, False, meter=meter)
                session.prepare()
                sessions[name] = session
            report["models"] = {name: s.info()["providers"]["worker"]["model"]
                                for name, s in sessions.items()}

        for index, (label, item) in enumerate(cases.items()):
            results = {}
            row = dict(case=label, task=item.prompt, expected=item.expected, paired=False, results=results)
            rows.append(row)
            # Alternate which provider goes first. Never substitute an offline draft on error.
            for name in (names if index % 2 == 0 else names[::-1]):
                if live:
                    results[name], error = _attempt(sessions[name], item)
                    if error:
                        raise error
                else:
                    draft = item.reference if name == "reference" else item.near_miss
                    results[name] = dict(correct=item.grade(draft))
            row["paired"] = True
    except LiveError as exc:
        report.update(status=exc.status, error=exc.details)

    report["paired"] = sum(row["paired"] for row in rows)
    report["summary"] = {name: _summary(name, rows, live) for name in names}
    report["retries"] = sum(s.retries for s in sessions.values())
    return report


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, allow_abbrev=False)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--live", action="store_true",
                        help="Send built-in tasks to OpenAI and Anthropic. Two paid calls per task.")
    parser.add_argument("--max-requests", type=int, default=6)
    parser.add_argument("--max-cost-usd", type=float, default=0.01)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        limits = LiveLimits(max_requests=args.max_requests, max_cost_usd=args.max_cost_usd)
    except ValueError as exc:
        parser.error(str(exc))
    report = compare(case=args.case, live=args.live, limits=limits)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{report['mode']} | {report['paired']}/{report['tasks']} paired tasks")
        for name, stats in report["summary"].items():
            score = f"{stats['correct']}/{stats['paired']}" if stats["paired"] else "no paired score"
            line = f"{name} | {score}"
            if args.live:
                latency = "n/a" if stats["mean_ms"] is None else f"{stats['mean_ms']:.1f} ms"
                line += (f" | mean {latency} | {stats['input_tokens']} input, {stats['output_tokens']} output"
                         f" | ${stats['estimated_usd']:.9f} estimated | ${stats['reserved_usd']:.6f} reserved")
            print(line)
        if "error" in report:
            print(report["status"], report["error"]["message"])
    return int(report["status"] != "completed")
