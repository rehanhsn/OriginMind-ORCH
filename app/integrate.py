"""Verify a shared interface and publish only compatible contributions."""
import argparse
from http.client import HTTPException
import json
from pathlib import Path
import sqlite3
import sys

from app.code_repair import BROKEN, CodeWriter, offline, repair
from app.execution import execute
from app.models import load_key
from app.usage import ModelError
from app.integration import checked_spec, integrate, validate_spec
from app.workspace import Workspace


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "users.json"
RUNTIME = EXAMPLE.with_name("runtime.json")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON keys make the contract ambiguous")
    return obj


def explain(result):
    for index, step in enumerate(result["history"], 1):
        print(f"Check {index} | {len(step['findings'])} conflicting fields")
        for item in step["findings"]:
            details = ", ".join(f"{role}={value or '(missing)'}"
                                for role, value in item["observed"].items())
            print(f"  {item['field']} | {details}")
            if item["expected"] is None:
                print(f"    Decision needed. Set requirements.{item['field']}.")
            else:
                print(f"    Required {item['expected']} | Responsible: {', '.join(item['owners'])}")
    print(f"Contract: {result['status']} | Agent calls: {result['calls']}")
    if "execution" in result:
        report = result["execution"]
        for index, run in enumerate(report["runs"], 1):
            print(f"Test run {index}")
            for check in run["checks"]:
                if check["passed"]:
                    print(f"  PASS {check['name']}")
                else:
                    print(f"  FAIL {check['name']} | expected {check['expected']}, "
                          f"observed {check['actual']}")
            for owner, fix in run["repairs"].items():
                print(f"  Repair assigned to {owner}: {fix}")
        print(f"Execution: {report['status']} | Agent calls: {sum(report['calls'].values())}")
        if report["status"] != "passed":
            print("No revision published.")
            return
    if "code_repair" in result:
        code = result["code_repair"]
        for index, attempt in enumerate(code["attempts"]):
            if "rejected" in attempt:
                print(f"Rejected before execution: {attempt['rejected']}")
                continue
            failures = [c for c in attempt["checks"] if not c["passed"]]
            print(f"Code trial {index} | {len(failures)} failed\n{attempt['source']}")
            for check in failures:
                print(f"  {check['name']} expected {check['expected']}, observed {check['actual']}")
        print(f"Code: {code['status']} | {code['provider']} proposals: {code['proposals']}")
        if not result["accepted"]:
            print("No revision published.")
            return
    if result["status"] == "verified":
        print(f"Combined contract: {result['tree']['answer']}")
        if "project" in result:
            print(f"Saved {result['project']['name']} v{result['project']['version']}")
    else:
        print("No revision published.")


def main(argv=None, *, static_only=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", help="Read and save a named interface project")
    parser.add_argument("--spec", type=Path, help="Use an explicit JSON contract and proposals")
    parser.add_argument("--max-revisions", type=int, default=1)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--execute", action="store_true", help="Test the local HTTP and SQLite app")
    parser.add_argument("--repair-code", choices=("offline", "openai"),
                        help="Execute and repair the client extractor. OpenAI can incur charges.")
    parser.add_argument("--max-proposals", type=int, choices=range(4), default=2)
    parser.add_argument("--runtime", type=Path, help="Use these JSON component settings and execute")
    parser.add_argument("--max-repairs", type=int, choices=(0, 1, 2), default=1,
                        help="Runtime repair rounds after the initial test")
    parser.add_argument("--endpoint", help="Set a new required API path")
    parser.add_argument("--id-field", help="Set the required shared identifier name")
    parser.add_argument("--id-type", choices=("integer", "string", "uuid"))
    args = parser.parse_args(argv)
    client = None
    try:
        project = Workspace(args.project) if args.project is not None else None
        base, audience, prior = project.read() if project else (0, "general", None)
        if prior and prior.get("kind") != "interface":
            raise ValueError("Use a separate project name for interfaces")
        if prior and not args.spec:
            spec = checked_spec(prior)
        else:
            spec = json.loads((args.spec or EXAMPLE).read_text(encoding="utf-8-sig"),
                              object_pairs_hook=unique_object)
        validate_spec(spec)
        if prior and args.spec:
            # Omission does not erase a rule from the last verified project.
            spec["requirements"] = {**prior["requirements"], **spec["requirements"]}
        for key in ("endpoint", "id_field", "id_type"):
            if getattr(args, key) is not None:
                spec["requirements"][key] = getattr(args, key)
        result = integrate(spec, max_revisions=args.max_revisions, workers=args.workers)
        verified = result["status"] == "verified"
        saved = prior.get("execution") if prior else None
        if static_only and (args.execute or args.runtime or saved or args.repair_code):
            raise ValueError("Static-only mode blocks execution")
        if verified and (args.execute or args.runtime or saved or args.repair_code):
            if saved and not args.runtime:
                settings = saved["settings"]
            else:
                settings = json.loads((args.runtime or RUNTIME).read_text(encoding="utf-8-sig"),
                                      object_pairs_hook=unique_object)
            report = execute(result, settings, max_repairs=args.max_repairs, workers=args.workers)
            result["execution"] = report
            verified = report["status"] == "passed"
            result["accepted"] = verified
        previous_code = prior.get("code_repair") if prior else None
        if verified and (args.repair_code or previous_code):
            def propose(task, source, failures):
                nonlocal client
                if args.repair_code == "openai":
                    if client is None:
                        client = CodeWriter(load_key())
                    return client.propose(task, source, failures)
                return offline(task, source, failures)

            code = repair(result, propose, provider=args.repair_code or "replay",
                          limit=args.max_proposals if args.repair_code else 0,
                          start=previous_code["source"] if previous_code else BROKEN)
            result["code_repair"] = code
            verified = result["accepted"] = code["status"] == "passed"
        if project and verified:
            result["project"] = dict(name=project.name, version=base + 1)
            project.publish(base, audience, result)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            explain(result)
        return 0 if verified else 1
    except ModelError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 3
    except ValueError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error, HTTPException) as exc:
        print(f"Local file, database or HTTP operation failed ({type(exc).__name__}).",
              file=sys.stderr)
        return 3
    finally:
        if client:
            print(client.meter.summary(), file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
