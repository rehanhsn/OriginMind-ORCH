"""Verify a shared interface and publish only compatible contributions."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

from integration import checked_spec, integrate, validate_spec
from workspace import Workspace


EXAMPLE = Path(__file__).with_name("examples") / "users.json"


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
    print(f"Result: {result['status']} | Agent calls: {result['calls']}")
    if result["status"] == "verified":
        print(f"Combined contract: {result['tree']['answer']}")
        if "project" in result:
            print(f"Saved {result['project']['name']} v{result['project']['version']}")
    else:
        print("No revision published.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", help="Read and save a named interface project")
    parser.add_argument("--spec", type=Path, help="Use an explicit JSON contract and proposals")
    parser.add_argument("--max-revisions", type=int, default=1)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--endpoint", help="Set a new required API path")
    parser.add_argument("--id-field", help="Set the required shared identifier name")
    parser.add_argument("--id-type", choices=("integer", "string", "uuid"))
    args = parser.parse_args(argv)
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
        if project and verified:
            result["project"] = dict(name=project.name, version=base + 1)
            project.publish(base, audience, result)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            explain(result)
        return 0 if verified else 1
    except ValueError as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error):
        print("Could not read the specification or access project storage.", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
