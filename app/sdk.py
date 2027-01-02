"""Small, synchronous Python API. Importing it does not start a workflow."""
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

from .orchestrator import Attempt
from .providers import LiveError, LiveLimits, LiveSession, Provider


Worker = Callable[[str, str, tuple[str, ...]], str]
Check = Callable[[str, str], list[str] | tuple[str, ...]]


@dataclass(frozen=True)
class Edit:
    """Replace one unique occurrence in an existing project source file."""
    path: str
    before: str
    after: str

    def __post_init__(self) -> None:
        if not all(isinstance(v, str) for v in (self.path, self.before, self.after)):
            raise TypeError("Edit fields must be strings")
        if not self.path or not self.before or self.before == self.after:
            raise ValueError("Provide a file, nonempty match and different replacement")


@dataclass(frozen=True)
class Result:
    """A single call's outcome. None for verified means no final independent check."""
    status: str
    details: dict[str, Any]
    metrics: dict[str, Any]
    answer: str | None = None
    verified: bool | None = None
    patch: str = ""

    @property
    def verified_answer(self) -> str | None:
        """Withhold unchecked drafts, rejected answers and incomplete results."""
        return self.answer if self.verified is True else None

    @property
    def attempts(self) -> tuple[Attempt, ...]:
        """Completed review history in order. Provider errors omit draft text."""
        if self.metrics.get("command") != "review":
            return ()
        return tuple(Attempt(row["draft"], tuple(row["criticism"]), tuple(row["failures"]))
                     for row in self.details.get("attempts", ()))

    def to_dict(self) -> dict[str, Any]:
        """Return an independent copy suitable for json.dumps."""
        return asdict(self)


def _integer(name: str, value: int, low: int, high: int) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer from {low} to {high}")


def _threshold(value: float) -> None:
    if type(value) not in (float, int) or not 0 <= value <= 1:
        raise ValueError("min_confidence must be a number from 0 to 1")


def _feedback(check: Check, goal: str, draft: str) -> tuple[str, ...]:
    issues = check(goal, draft)
    if not isinstance(issues, (list, tuple)) or not all(isinstance(s, str) and s.strip() for s in issues):
        raise TypeError("A check must return a list or tuple of issues. Return () to approve.")
    return tuple(issues)


def _failure(session: LiveSession, error: LiveError, metrics: dict[str, Any]) -> Result:
    return Result(error.status, dict(error=error.details, **session.info()), metrics)


@dataclass(frozen=True, kw_only=True)
class Orchestrator:
    """Reusable settings. Only explicitly named providers send model requests."""
    workers: int = 2
    max_revisions: int = 2
    static_only: bool = False

    def __post_init__(self) -> None:
        _integer("workers", self.workers, 1, 3)
        _integer("max_revisions", self.max_revisions, 0, 2)
        if type(self.static_only) is not bool:
            raise TypeError("static_only must be a boolean")

    def _plan(self, task: str, max_steps: int, session: LiveSession | None = None) -> dict[str, Any]:
        from .models import valid_text
        from .task_plan import PROMPT, SCHEMA, offline, validate

        _integer("max_steps", max_steps, 1, 6)
        if not valid_text(task, 500):
            raise ValueError("Use a single-line task of 1 to 500 printable characters")
        if session is None:
            proposal = offline(task, max_steps)
        else:
            session.prepare()
            proposal = session.ask("planner", PROMPT, dict(request=task, max_steps=max_steps), SCHEMA)
        try:
            plan = validate(proposal, max_steps, workers=self.workers, static_only=self.static_only)
        except ValueError:
            if session is None:
                raise
            raise session.invalid("planner") from None
        if session is None:
            return dict(plan, provider="offline")
        return dict(plan, provider=session.roles["planner"], **session.info())

    def plan(self, task: str, *, max_steps: int = 4,
             provider: Provider | Literal["offline"] = "offline",
             limits: LiveLimits = LiveLimits()) -> Result:
        """Preview the dependency graph for a supported task without executing it."""
        from .metrics import collect

        with collect("plan") as metrics:
            session = LiveSession({"planner": provider}, limits, self.static_only) if provider != "offline" else None
            try:
                plan = self._plan(task, max_steps, session)
            except LiveError as error:
                assert session is not None
                return _failure(session, error, metrics)
        return Result(plan["status"], plan, metrics)

    def generate(self, task: str, *, provider: Provider, limits: LiveLimits = LiveLimits()) -> Result:
        """Ask one provider for a draft. No independent verification is implied."""
        from .metrics import collect, timed

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Provide a nonempty task")
        with collect("generate") as metrics:
            session = LiveSession({"worker": provider}, limits, self.static_only)
            try:
                session.prepare()
                answer = timed("worker", session.write, task, "", ())
            except LiveError as error:
                return _failure(session, error, metrics)
        return Result("generated", session.info(), metrics, answer=answer)

    def compare_providers(self, *, case: str | None = None, live: bool = False,
                          limits: LiveLimits = LiveLimits()) -> Result:
        """Grade paired drafts on fixed prompts. The default tests the grading controls offline."""
        from .metrics import collect
        from .provider_comparison import compare

        with collect("providers") as metrics:
            report = compare(case=case, live=live, limits=limits, static_only=self.static_only)
        return Result(report["status"], report, metrics)

    def run(self, task: str, *, max_steps: int = 4) -> Result:
        """Execute a validated built-in plan in order. Stop on a failed prerequisite."""
        from .metrics import collect, timed

        with collect("run") as metrics:
            plan = timed("planning", self._plan, task, max_steps)
            if plan["status"] != "ready":
                return Result(plan["status"], plan, metrics)
            results = {}
            verified = True
            answer = None
            for step in plan["steps"]:
                report = timed(step["route"]["domain"], self._execute, step)
                results[step["id"]] = report
                if report.get("accepted") is False:
                    return Result("failed", dict(plan=plan, results=results), metrics, verified=False)
                verified = verified and report.get("accepted") is True
                answer = (report["code_repair"]["source"] if "code_repair" in report
                          else report["tree"]["answer"])
        return Result("completed", dict(plan=plan, results=results), metrics,
                      answer=answer, verified=True if verified else None)

    def _execute(self, step: dict[str, Any]) -> dict[str, Any]:
        import json
        from . import code_repair, execution, integration
        from .delegate import offline
        from .delegation import Limits, delegate
        from .paths import EXAMPLES

        route = step["route"]
        if route["domain"] == "portfolio":
            return delegate(step["action"], offline, Limits(max_calls=route["max_calls"]),
                            workers=route["workers"])
        if route["domain"] != "interface" or route["strategy"] not in ("contract", "execution", "code repair"):
            raise ValueError("Unsupported workflow")

        spec = json.loads((EXAMPLES / "users.json").read_text(encoding="utf-8-sig"))
        report = integration.integrate(spec, workers=self.workers, max_revisions=self.max_revisions)
        report["accepted"] = report["status"] == "verified"
        if report["accepted"] and route["strategy"] in ("execution", "code repair"):
            settings = json.loads((EXAMPLES / "runtime.json").read_text(encoding="utf-8-sig"))
            report["execution"] = execution.execute(report, settings, workers=self.workers,
                                                    max_repairs=self.max_revisions)
            report["accepted"] = report["execution"]["status"] == "passed"
        if report["accepted"] and route["strategy"] == "code repair":
            report["code_repair"] = code_repair.repair(report, code_repair.offline,
                                                       limit=self.max_revisions)
            report["accepted"] = report["code_repair"]["status"] == "passed"
        return report

    def review(self, task: str, *, worker: Worker | Provider, critic: Check | Provider,
               verifier: Check, limits: LiveLimits = LiveLimits()) -> Result:
        """Review with callbacks or named providers. The verifier is always local."""
        from .metrics import collect, timed
        from .orchestrator import run

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Provide a nonempty task")
        if (not callable(verifier) or not all(callable(r) or isinstance(r, str)
                                              for r in (worker, critic))):
            raise TypeError("Use callbacks or provider names and a callable verifier")
        roles: dict[str, Provider] = {}
        if isinstance(worker, str):
            roles["worker"] = worker
        if isinstance(critic, str):
            roles["critic"] = critic
        session = LiveSession(roles, limits, self.static_only)
        writer = session.write if isinstance(worker, str) else worker
        reviewer = session.critique if isinstance(critic, str) else critic

        def write(goal: str, previous: str, feedback: tuple[str, ...]) -> str:
            draft = timed("worker", writer, goal, previous, feedback)
            if not isinstance(draft, str) or not draft.strip():
                raise TypeError("The worker must return a nonempty string")
            return draft

        with collect("review") as metrics:
            try:
                session.prepare()
                history = run(task, write,
                              lambda g, d: timed("critic", _feedback, reviewer, g, d),
                              lambda g, d: timed("verifier", _feedback, verifier, g, d),
                              max_revisions=self.max_revisions)
            except LiveError as error:
                return _failure(session, error, metrics)
        last = history[-1]
        repeated = any(step.draft == last.draft for step in history[:-1])
        status = "accepted" if last.accepted else "stalled" if repeated else "revision limit"
        details = session.info() if roles else {}
        details["attempts"] = [asdict(step) for step in history]
        return Result(status, details, metrics,
                      answer=last.draft if last.accepted else None, verified=last.accepted)

    def hint(self, draft: str, *, key: str = "J", action: str = "jump", max_chars: int = 44,
             max_steps: int = 5, adaptive: bool = False, min_confidence: float | None = None) -> Result:
        """Route a single-key hint. A blocked result has no answer."""
        from .metrics import collect, timed
        from .routing import StepLimit, hint_plan, run_hint
        from .team import Task

        if not isinstance(draft, str) or type(adaptive) is not bool:
            raise TypeError("Use a string draft and a boolean adaptive flag")
        if min_confidence is not None:
            _threshold(min_confidence)
        elif adaptive:
            min_confidence = 0.8
        task = Task(key, action, max_chars, max_revisions=1)
        with collect("hint") as metrics:
            try:
                plan = timed("routing", hint_plan, task, draft, max_steps=max_steps,
                             min_confidence=min_confidence)
            except StepLimit as exc:
                return Result("blocked", dict(plan=exc.plan, result=None, blocked=str(exc)), metrics)
            outcome = timed("execution", run_hint, task, draft, plan["strategy"])
        delivered = outcome["delivered"]
        return Result("delivered" if delivered else "withheld", dict(plan=plan, result=outcome),
                      metrics, answer=outcome["answer"] if delivered else None,
                      verified=delivered if plan["uses_verifier"] else None)

    def project(self, path: str | Path, *, edits: Sequence[Edit] = (), fix: str | None = None,
                run_tests: bool = False, timeout: int = 30) -> Result:
        """Preview a checkout, or run trusted tests on copies and return a review patch."""
        from .metrics import collect
        from .project import project

        if type(run_tests) is not bool:
            raise TypeError("run_tests must be a boolean")
        if self.static_only and run_tests:
            raise ValueError("Static-only mode blocks project tests")
        _integer("timeout", timeout, 1, 300)
        if not isinstance(path, (str, Path)) or not str(path).strip():
            raise ValueError("Provide a project path")
        if fix is not None and (not isinstance(fix, str) or not fix.partition(":")[0].endswith(".py")
                                or not fix.partition(":")[2].isidentifier()):
            raise ValueError("Provide a file.py:function target")
        if not isinstance(edits, Sequence) or isinstance(edits, (str, bytes)):
            raise TypeError("Provide a sequence of Edit objects")
        requests = []
        for edit in edits:
            if not isinstance(edit, Edit):
                raise TypeError("Use Edit objects for proposed changes")
            requests.append((edit.path, edit.before, edit.after))
        with collect("project") as metrics:
            report = project(Path(path).absolute(), edits=requests, fix=fix,
                             run=run_tests, timeout=timeout)
        status = report["status"]
        return Result(status, report, metrics, patch=report["patch"],
                      verified=status in ("passed", "review") if run_tests else None)

    def reliability(self, *, projects: bool = False, min_confidence: float = 0.8,
                    max_steps: int = 5) -> Result:
        """Compare offline policies. Optionally run the six bundled project suites."""
        from .metrics import collect
        from .reliability import assess

        _threshold(min_confidence)
        _integer("max_steps", max_steps, 1, 5)
        if type(projects) is not bool:
            raise TypeError("projects must be a boolean")
        if self.static_only and projects:
            raise ValueError("Static-only mode blocks project tests")
        with collect("reliability") as metrics:
            data = assess(threshold=min_confidence, max_steps=max_steps, projects=projects)
        return Result("passed" if data["passed"] else "failed", data, metrics, verified=data["passed"])
