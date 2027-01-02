"""Run with a fresh environment's Python after installing an OriginMind artifact."""
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    package = distribution("originmind")
    files = {str(path) for path in package.files}
    required = {"originmind/examples/" + name + ".json"
                for name in ("ambiguous", "cycle", "runtime", "users", "verify-first")}
    required.add("originmind/routing_profile.json")
    sdk = tuple(map(int, package.version.split(".")[:2])) >= (0, 6)
    if sdk:
        required.update({"originmind/sdk.py", "originmind/py.typed", "originmind/examples/review.py"})
        if package.version != "0.6.0.dev0":
            required.add("originmind/providers.py")
        if package.version not in ("0.6.0.dev0", "0.6.0.dev1"):
            required.add("originmind/provider_comparison.py")
    if tuple(map(int, package.version.split(".")[:2])) >= (0, 5):
        required.update(f"originmind/{name}.py" for name in ("meaning", "confidence", "reliability"))
    if tuple(map(int, package.version.split(".")[:2])) >= (0, 4):
        required.update(f"originmind/{name}.py" for name in (
            "unseen", "unseen_cases", "wording", "project_cases",
            "project_routing", "metrics", "live_routing",
        ))
    require(required <= files, f"Missing package data: {required - files}")
    scripts = Path(sysconfig.get_path("scripts"))
    command = scripts / ("originmind.exe" if os.name == "nt" else "originmind")
    with TemporaryDirectory() as directory:
        root = Path(directory)
        data = root / "local data"
        env = os.environ.copy()
        for name in ("PYTHONPATH", "PYTHONHOME", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
            env.pop(name, None)
        env["ORIGINMIND_HOME"] = str(data)

        def run(*args, module=False):
            prefix = [sys.executable, "-I", "-m", "originmind"] if module else [str(command)]
            return subprocess.run([*prefix, *args], cwd=root, env=env, check=True, timeout=90,
                                  stdout=subprocess.PIPE, text=True).stdout

        # A wheel must work without access to the checkout's app and examples directories.
        version = "OriginMind " + package.version
        require(run("--version").strip() == run("--version", module=True).strip() == version,
                "Version or entry point mismatch")
        if package.version != "0.1.0":
            health = json.loads(run("doctor", "--json"))
            require(health["ok"] and health["version"] == package.version,
                    "Installed diagnostics failed")
            require(not data.exists(), "Diagnostics created persistent state")
            sample = root / "sample project"
            sample.mkdir()
            (sample / "test_sample.py").write_text(
                "raise RuntimeError('Project code must not run during diagnosis')\n", encoding="utf8")
            preview = json.loads(run("doctor", str(sample), "--json", module=True))
            require(preview["ok"] and any(c["name"] == "discovery" for c in preview["checks"]),
                    "Installed project inspection failed")
            if sdk:
                # This consumer has neither the source tree nor its import paths.
                client = """
import json
from unittest.mock import patch
from originmind import Edit, Orchestrator, Result, __version__
from originmind.examples.review import quote

team = Orchestrator()
result = quote(50)
assert isinstance(result, Result) and result.verified and result.answer == "$0"
assert len(result.details["attempts"]) == 2
if __version__ not in ("0.6.0.dev0", "0.6.0.dev1", "0.6.0.dev2"):
    from originmind import Attempt
    restored = Result(**json.loads(json.dumps(result.to_dict())))
    first, last = restored.attempts
    assert isinstance(first, Attempt) and first.failures and not first.accepted
    assert last.accepted and last.draft == restored.verified_answer == "$0"
    assert team.hint("Press J to jump.").verified_answer is None
    comparison = team.compare_providers()
    assert comparison.details["paired"] == 3 and comparison.metrics["api_calls"] == 0
    assert comparison.verified_answer is None and comparison.attempts == ()
assert team.run("Verify API contract").verified
assert team.project("sample project").status == "preview"
if __version__ != "0.6.0.dev0":
    from originmind import LiveLimits, Provider
    with patch("http.client.HTTPSConnection", side_effect=AssertionError):
        for service in ("openai", "anthropic"):
            blocked = team.generate("hello", provider=service, limits=LiveLimits(max_requests=1))
            assert blocked.status == "blocked" and blocked.details["error"]["code"] == "credentials"
            assert blocked.answer is None and blocked.metrics["api_calls"] == 0
print(json.dumps(team.hint("Press J twice to jump.").to_dict()))
"""
                output = subprocess.run([sys.executable, "-I", "-c", client], cwd=root, env=env,
                                        check=True, timeout=90, capture_output=True, text=True)
                hint = json.loads(output.stdout)
                require(hint["verified"] and hint["answer"] == "Press J to jump."
                        and hint["metrics"]["api_calls"] == 0 and not output.stderr,
                        "Installed Python SDK failed")
                require(not data.exists(), "SDK created persistent state")
        if "originmind/provider_comparison.py" in files:
            controls = json.loads(run("providers", "--json"))
            require(controls["mode"] == "offline controls" and controls["paired"] == 3
                    and controls["summary"]["reference"]["correct"] == 3
                    and controls["summary"]["near_miss"]["correct"] == 0,
                    "Provider comparison controls failed")
        require("originmind plan" in run("plan", "--help"), "Invalid command help")
        require(json.loads(run("plan", "Verify API contract", "--json"))["provider"] == "offline",
                "Unexpected planning provider")
        require(json.loads(run("run", "--draft", "Press J.", "--plan"))["domain"] == "hint",
                "Routing profile unavailable")
        run("benchmark", "--case", "extra-step-F", "--json")
        # Older published artifacts predate compare. check_release verifies the
        # current build contains every application module before installation.
        if "originmind/compare.py" in files:
            comparison = json.loads(run("compare", "--json"))
            require(comparison["tasks"] == 24 and comparison["api_calls"] == 0,
                    "Offline review comparison unavailable")
        if "originmind/unseen.py" in files:
            unseen = json.loads(run("unseen", "--case", "map-repeat", "--json"))
            require(unseen["api_calls"] == 0 and unseen["summary"]["routed"]["correct"] == 1
                    and unseen["cases"][0]["plan"]["strategy"] == "D",
                    "Unfamiliar hint routing failed")
        if "originmind/wording.py" in files:
            pairs = json.loads(run("unseen", "--pairs", "--json"))
            semantic = "originmind/meaning.py" in files
            require(pairs["wording"]["routed"]["preserved"] == (9 if semantic else 8)
                    and pairs["wording"]["routed"]["invalid_preserved"] == 0
                    and pairs["summary"]["routed"]["correct"] == 18,
                    "Hint preservation failed")
            if semantic:
                meaning = json.loads(run("unseen", "--meaning", "--json"))
                require(meaning["wording"]["routed"]["preserved"] == 6
                        and meaning["wording"]["routed"]["invalid_preserved"] == 0
                        and meaning["summary"]["routed"]["correct"] == 14,
                        "Semantic verification failed")
        if "originmind/reliability.py" in files:
            data_check = json.loads(run("reliability", "--check", "--json"))
            require(data_check["passed"] and data_check["drafts"] == 64
                    and data_check["api_calls"] == 0, "Reliability check failed")
            repaired = json.loads(run("project-routing", "--case", "rounding", "--adaptive", "--json"))
            require(repaired["summary"]["adaptive"]["verified"] == 1
                    and repaired["cases"][0]["results"]["adaptive"]["recovered"], "Recovery failed")
        if "originmind/project_routing.py" in files:
            projects = json.loads(run("project-routing", "--case", "checkout", "--json"))
            require(projects["summary"]["routed"]["verified"] == 1
                    and projects["summary"]["first"]["blocked"] == 1,
                    "Project routing comparison failed")
        if "originmind/metrics.py" in files:
            measured = subprocess.run([str(command), "--metrics-json", "unseen", "--case", "map-repeat",
                                       "--json"], cwd=root, env=env, check=True, timeout=90,
                                      capture_output=True, text=True)
            metrics = json.loads(measured.stderr.splitlines()[-1])
            require(json.loads(measured.stdout)["drafts"] == 1 and metrics["api_calls"] == 0
                    and metrics["stages"]["routing"]["calls"] == 1 and metrics["elapsed_ms"] >= 0,
                    "Run metrics missing or mixed with command output")
        if "originmind/live_routing.py" in files:
            routes = json.loads(run("live-routing", "--case", "map-repeat", "--json"))
            require(routes["mode"] == "offline" and routes["actual_usage"]["api_calls"] == 0
                    and routes["routes"]["local"]["strategy"] == "D"
                    and routes["routes"]["local"]["status"] == "correct",
                    "Offline preview of live routing failed")
        if "originmind/capacity.py" in files:
            capacity = json.loads(run("capacity", "--brief", "interface", "--budget", "tight", "--json"))
            require(capacity["summary"]["even"]["stranded_pairs"] == 1
                    and capacity["summary"]["planned"]["matched"] == 1,
                    "Branch capacity comparison failed")
        for name in ("project", "diagnose", "checkout", "packing", "shipping", "edges", "repair", "transfer"):
            output = run("example", name)
            if name == "repair":
                require("Status: review" in output and "Tests confirmed: 6" in output, "Repair failed")
        run("integrate", "--project", "check")
        run("workspace", "check", "--json")
        run("plan", "Plan introduction and contact", "--run", "--replan", "offline", "--checkpoint", "check")
        for name in ("projects.sqlite3", "recovery.sqlite3"):
            require((data / name).is_file(), f"Missing {name}")
        require(not (data / "usage.sqlite3").exists(), "Offline commands created a usage ledger")
        require(not (root / ".originmind").exists(), "Unexpected working directory writes")
        print(f"{version} on Python {sys.version.split()[0]} passed installed checks and all eight examples.")


if __name__ == "__main__":
    main()
