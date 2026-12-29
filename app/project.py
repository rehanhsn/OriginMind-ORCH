"""Inspect a local Python project, test scoped changes and return a review patch."""
import argparse
import ast
from difflib import unified_diff
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

from . import bug, coordinate, definitions
from . import challenge as challenges
from . import feature as connected
from .models import load_key, valid_text
from .project_files import DiscoveryError, inspect_project, run_tests, snapshot, test_file
from .registry import AgentFactory, Registry
from .usage import ModelError


OPERATORS = {"<": "<=", "<=": "<", ">": ">=", ">=": ">"}
GOAL = "Verify a local Python project without editing its checkout"


def source(files, name):
    if (name not in files or not re.fullmatch(r"[\w./-]+\.py", name)
            or test_file(name)):
        raise ValueError("Choose an existing non-test Python file using a project-relative path")
    return files[name].decode("utf8")


def edit(goal, files, request):
    name, before, after = request
    text = source(files, name)
    if not before or before == after or text.count(before) != 1:
        raise ValueError("An edit needs one unique match and a different replacement")
    updated = text.replace(before, after, 1).encode("utf8")
    compile(updated, name, "exec")
    return updated


def boundaries(goal, files, target):
    """Propose one inclusive/exclusive change at a time inside a named function."""
    name, _, function = target.partition(":")
    text = source(files, name)
    definitions = [node for node in ast.parse(text).body
                   if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == function]
    if len(definitions) != 1:
        raise ValueError("Use file.py:function with one top-level function")
    lines = files[name].splitlines(keepends=True)
    choices = []
    pending = list(definitions[0].body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        pending.extend(ast.iter_child_nodes(node))
        if not isinstance(node, ast.Compare):
            continue
        for left, right in zip([node.left, *node.comparators], node.comparators):
            if left.end_lineno != right.lineno:
                continue
            index = right.lineno - 1
            line = lines[index]
            between = line[left.end_col_offset:right.col_offset]
            match = re.fullmatch(rb"[\s)]*([<>]=?)[\s(]*", between)
            if not match:
                continue
            start = left.end_col_offset + match.start(1)
            end = left.end_col_offset + match.end(1)
            operator = OPERATORS[match[1].decode()].encode()
            changed = line[:start] + operator + line[end:]
            data = b"".join([*lines[:index], changed, *lines[index + 1:]])
            compile(data, name, "exec")
            choices.append({name: data})
            if len(choices) > 4:
                raise ValueError("More than four boundaries. Narrow the change with --edit.")
    if not choices:
        raise ValueError("No supported comparison in this function")
    return choices


def patch_text(files, changes):
    chunks = []
    for name, data in sorted(changes.items()):
        before = files.get(name, b"").decode("utf8").replace("\r\n", "\n")
        after = data.decode("utf8").replace("\r\n", "\n")
        for line in unified_diff(before.splitlines(True), after.splitlines(True),
                                 fromfile="a/" + name if name in files else "/dev/null",
                                 tofile="b/" + name):
            chunks.append(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n")
    return "".join(chunks)


def verify(goal, baseline, result):
    return (result["passed"] and result["ids"] == baseline["ids"]
            and result["skipped"] == baseline["skipped"])


def project(root, *, edits=(), fix=None, run=False, timeout=180,
            issue=None, propose=None, attempts=1, coordinated=False, feature=None, module=None,
            challenge=None, contract=None, generate=None):
    if isinstance(module, (tuple, list)) and len(module) == 1:
        module = module[0]
    multi = isinstance(module, (tuple, list))
    if challenge is not None:
        if (issue is not None or edits or fix or coordinated or (not feature and attempts != 1)
                or (feature and propose and not generate)):
            raise ValueError("Challenge an existing function or a feature with an independent test writer")
    elif contract is not None or generate is not None:
        raise ValueError("Use a contract and test writer with a challenge target")
    if (feature is None) != (module is None) or (feature is not None and
            (not valid_text(feature, 360) or issue or fix or edits or coordinated)):
        raise ValueError("Give a single-line feature up to 360 characters and a target module")
    if coordinated and not issue:
        raise ValueError("Coordinated repairs need a bug report")
    if issue is not None and (not valid_text(issue, 360) or fix or edits):
        raise ValueError("Give one single-line bug report up to 360 characters without other edits")
    if type(attempts) is not int or not 1 <= attempts <= 3:
        raise ValueError("Choose one to three model attempts")
    if (fix and edits) or len(edits) > 4 or not 1 <= timeout <= 300:
        raise ValueError("Choose one repair or up to four edits and a timeout of 1–300 seconds")
    registry = Registry(max_agents=14 if challenge else 10, max_children=7)
    actions = {"Scout": inspect_project, "Tester": run_tests, "Locator": bug.locate,
               "Editor": edit, "Repairer": boundaries, "Reviewer": verify,
               "Expression editor": bug.apply_expression, "File editor": coordinate.edit_file}
    if feature:
        actions.update({"Definition reviewer": connected.validate if multi else definitions.validate,
                        "Module editor": definitions.stage,
                        "Feature verifier": definitions.verify})
    if propose is not None:
        actions["Diagnostician"] = propose
    if challenge and generate:
        actions.update({"Case planner": challenges.inspect_function, "Test writer": generate,
                        "Case reviewer": challenges.render, "Challenger": challenges.faults})
    factory = AgentFactory(registry, actions)
    scout = factory.create("Scout")
    files, inventory = scout.run(GOAL, root)
    plan = ["Scout: inspect project", f"Tester: discover test*.py in {inventory['discovery']}"]
    report = dict(status="preview", inventory=inventory, plan=plan, trials=[], patch="")
    targets = [entry[0] for entry in edits] if not fix else [fix.partition(":")[0]]
    if len(set(targets)) != len(targets):
        raise ValueError("Only one edit per file is supported")
    for name in targets:
        source(files, name)
        plan.append(("Repairer: test boundaries in " + fix) if fix else "Editor: update " + name)
    if issue:
        plan.append("Locator: rank expressions from the bug report and failed tests")
        if not propose:
            plan.append("Preview: show the model input locally")
        elif coordinated:
            plan.extend(["Coordinator: assign changes across files",
                         "Editors: combine changes and test competing edits separately"])
        else:
            plan.append("Diagnostician: select a site and propose a fix")
    if feature:
        if multi:
            originals = connected.targets(root, files, module)
            plan.append("Feature writer: connect " + ", ".join(originals))
            plan.append("Tester: check that tests call new code in every selected module")
        else:
            original = definitions.target(root, files, module)
            plan.append(f"Feature writer: plan definitions in {module}")
        if propose:
            plan.append("Definition reviewer: check imports, names and syntax before staging")
        else:
            plan.append("Preview: show the request locally after the baseline")
    if challenge is not None:
        modules = module if multi else [module] if module else []
        spec = challenges.target(root, files, challenge, contract, modules)
        plan.append(f"Test writer: derive edge cases from the contract for {challenge}")
        if feature and attempts > 1:
            plan.append(f"Repair: keep those cases fixed across up to {attempts} code proposals")
        plan.append("Challenger: compare the original and expanded suites on temporary faults")
    if targets or ((issue or feature) and propose) or generate:
        plan.append("Reviewer: verify test coverage and repeat in a clean copy")
    if not run:
        return report
    if inventory["discovery_issues"]:
        raise DiscoveryError(inventory["discovery_issues"][0])
    tester = factory.create("Tester", parent_id=scout.id)
    baseline = tester.run(GOAL, files, timeout)
    report.update(baseline=baseline, status="passed" if baseline["passed"] else "failed")
    if feature:
        if baseline["passed"]:
            return report
        if multi:
            report["context"] = connected.context(feature, originals, baseline["failures"])
            report["dependencies"] = []
        else:
            report["context"] = definitions.context(feature, module, original, baseline["failures"])
        report["diagnoses"] = []
        if propose is None:
            report["status"] = "preview"
            return report
        writer = factory.create("Diagnostician", parent_id=scout.id, label="Feature writer")
        inspector = factory.create("Definition reviewer", parent_id=writer.id)
        if multi:
            editors = {path: factory.create("Module editor", parent_id=writer.id, label="Editor for " + path)
                       for path in originals}
            proposals = connected.proposals(feature, originals, report, writer, inspector, editors, attempts)
        else:
            editor = factory.create("Module editor", parent_id=writer.id)
            proposals = definitions.proposals(feature, module, original, report, writer, inspector, editor, attempts)
    elif challenge:
        if not baseline["passed"]:
            return report
        if generate is None:
            report["context"] = challenges.inspect_function(contract, spec, files[spec["path"]])
            report["status"] = "preview"
            return report
        proposals = [{}]
    elif issue:
        if baseline["passed"]:
            return report
        locator = factory.create("Locator", parent_id=scout.id)
        sites = locator.run(issue, files, baseline["failures"], coordinated)
        if coordinated:
            report["coordination"] = []
            report["context"] = coordinate.context(issue, baseline["failures"], sites, files)
        else:
            report["context"] = bug.evidence(issue, baseline["failures"], sites)
        report["diagnoses"] = []
        if not sites or (coordinated and len({site.file for site in sites.values()}) < 2):
            report["status"] = "unsupported"
            return report
        if propose is None:
            report["status"] = "preview"
            return report
        if coordinated:
            writer = factory.create("Diagnostician", parent_id=locator.id, label="Coordinator")

            def make_editor(name):
                return factory.create("File editor", parent_id=writer.id, label="Editor for " + name)

            proposals = coordinate.proposals(issue, files, sites, report, writer, make_editor, attempts)
        else:
            writer = factory.create("Diagnostician", parent_id=locator.id)
            editor = factory.create("Expression editor", parent_id=writer.id)
            proposals = bug.proposals(issue, files, sites, report, writer, editor, attempts)
    elif not targets or (fix and baseline["passed"]):
        return report
    elif fix:
        repairer = factory.create("Repairer", parent_id=scout.id)
        proposals = repairer.run(GOAL, files, fix)
    else:
        changes = {}
        for request in edits:
            editor = factory.create("Editor", parent_id=scout.id, label="Editor for " + request[0])
            changes[request[0]] = editor.run(GOAL, files, request)
        proposals = [changes]
    reviewer = factory.create("Reviewer", parent_id=scout.id)
    verifier = factory.create("Feature verifier", parent_id=scout.id) if feature else reviewer

    def test_change(changes):
        if multi:
            sources = {path: changes[path] for path in originals}
            result = tester.run(GOAL, {**files, **changes}, timeout, connected.watch(originals, sources))
            if sorted(result.get("called", []) + result.get("unused", [])) != sorted(originals):
                raise ValueError("Missing module call evidence")
            return result
        return tester.run(GOAL, {**files, **changes}, timeout)

    standalone = challenge and not feature
    accepted = []
    challenger = None
    required = baseline
    for changes in proposals:
        candidate = baseline if standalone else test_change(changes)
        valid = verifier.run(GOAL, baseline, candidate) and not candidate.get("unused")
        trial = dict(result=candidate, accepted=valid)
        if not standalone:
            report["trials"].append(trial)
        if not valid:
            continue
        if challenge:
            staged = {**files, **changes}
            trial["accepted"] = False
            if challenger is None:
                required = candidate
                challenger = challenges.prepare(spec, staged, factory, scout.id, report)
                if challenger is None:
                    break
                evidence = report["challenge"]
            else:
                if not challenges.compare(required, candidate):
                    evidence["verdict"] = "changed discovery"
                    break
                signature = challenges.inspect_function(contract, spec, staged[spec["path"]])
                if signature != evidence["context"]:
                    evidence["verdict"] = "changed signature"
                    break
            proof = challenges.assess(spec, staged, required, tester, timeout, challenger, evidence)
            trial["checks"] = evidence["result"]
            trial["verdict"] = evidence["verdict"]
            if proof is None:
                repair = challenges.feedback(evidence)
                if not feature or not repair:
                    break
                trial["repair"] = repair
                continue
            extra, required = proof
            changes.update(extra)
            trial["accepted"] = True
        elif feature:
            required = candidate
        accepted.append(changes)
    report["status"] = "ambiguous" if len(accepted) > 1 else "rejected"
    if len(accepted) == 1:
        changes = accepted[0]
        if "regression" in report:
            regression = report["regression"]
            extra = {coordinate.TEST: regression["source"].encode("utf8")}
            required = dict(baseline, ids=sorted([*baseline["ids"], *regression["ids"]]))
            proof = tester.run(GOAL, {**files, **extra}, timeout)
            regression["before"] = proof
            expected = baseline["failures"] + [test + " (AssertionError)" for test in regression["ids"]]
            if (proof["ids"] != required["ids"] or proof["skipped"] != baseline["skipped"]
                    or sorted(proof["failures"]) != sorted(expected)):
                return report
            changes.update(extra)
        confirmation = test_change(changes)
        report["confirmation"] = confirmation
        if reviewer.run(GOAL, required, confirmation) and not confirmation.get("unused"):
            if snapshot(root) != files:
                raise ValueError("Project changed during verification. Start a fresh run.")
            diff = patch_text(files, changes)
            if diff:
                report.update(status="review", patch=diff)
    return report


def main(argv=None, *, prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("root", type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--fix", metavar="FILE:FUNCTION", help="Try boundary repairs after a failure")
    action.add_argument("--bug", help="Describe a bug. With --run, preview ranked source sites locally.")
    action.add_argument("--feature", help="Describe a feature covered by failing project tests")
    parser.add_argument("--module", action="append", help="Feature module. Repeat for up to four connected files")
    parser.add_argument("--challenge", metavar="FILE:FUNCTION", help="Generate and evaluate independent edge cases")
    parser.add_argument("--contract", help="Expected behavior for --challenge, without implementation details")
    parser.add_argument("--coordinate", action="store_true",
                        help="Plan a combined repair across two to four source files")
    parser.add_argument("--share-source", action="store_true",
                        help="Send the request to OpenAI. A challenge adds one paid test request")
    parser.add_argument("--attempts", type=int, choices=(1, 2, 3), default=1,
                        help="Maximum code proposals, excluding the separate test request (default 1)")
    action.add_argument("--edit", nargs=3, metavar=("FILE", "OLD", "NEW"), action="append",
                        help="Replace a unique string in a source file. Repeat for up to four files.")
    parser.add_argument("--run", action="store_true", help="Run trusted project code with local user permissions")
    parser.add_argument("--timeout", type=int, default=180, help="Seconds per suite (1–300)")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument("--patch", action="store_true", help="Print only a verified unified diff")
    args = parser.parse_args(argv)
    if args.coordinate and not args.bug:
        parser.error("--coordinate requires --bug")
    if args.share_source and not (args.run and (args.bug or args.feature or args.challenge)):
        parser.error("--share-source requires --bug, --feature or --challenge with --run")
    if args.attempts != 1 and not args.share_source:
        parser.error("--attempts requires --share-source")
    if args.patch and not (args.run and (args.fix or args.edit or args.share_source)):
        parser.error("--patch needs --run and an edit or repair")
    client = None

    def generate(goal, packet):
        nonlocal client
        test_writer = challenges.TestWriter(load_key(), meter=client.meter if client else None)
        if client is None:
            client = test_writer
        return test_writer.propose(goal, packet)

    def propose(goal, packet):
        nonlocal client
        if client is None:
            if args.feature:
                writer = connected.FeatureWriter if len(args.module) > 1 else definitions.FeatureWriter
            else:
                writer = coordinate.Coordinator if args.coordinate else bug.BugWriter
            client = writer(load_key())
        return client.propose(goal, packet)

    def stopped(kind, message, code):
        if args.json:
            print(json.dumps(dict(status="stopped", error=dict(kind=kind, message=message), patch="")))
        else:
            print(f"Stopped: {message}", file=sys.stderr)
        return code

    try:
        report = project(args.root, edits=args.edit or (), fix=args.fix, run=args.run, timeout=args.timeout,
                         issue=args.bug, propose=propose if args.share_source else None,
                         attempts=args.attempts, coordinated=args.coordinate,
                         feature=args.feature, module=args.module, challenge=args.challenge,
                         contract=args.contract, generate=generate if args.challenge and args.share_source else None)
    except ModelError as exc:
        return stopped("model", str(exc), 3)
    except sqlite3.Error:
        return stopped("storage", "Could not record model usage.", 3)
    except subprocess.TimeoutExpired:
        return stopped("timeout", f"Test timeout after {args.timeout}s. Check the suite or increase "
                       "--timeout up to 300 seconds. No patch returned.", 3)
    except DiscoveryError as exc:
        return stopped("discovery", str(exc), 2)
    except (ValueError, SyntaxError, OSError, RecursionError) as exc:
        return stopped("project", str(exc), 2)
    finally:
        if client:
            print(client.meter.summary(), file=sys.stderr)
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.patch:
        if not report["patch"]:
            print("No confirmed change to review.", file=sys.stderr)
            return 1
        sys.stdout.buffer.write(report["patch"].encode("utf8"))
    else:
        info = report["inventory"]
        print(f"{len(info['sources'])} Python files | {len(info['tests'])} test files")
        print("Possible external imports:", ", ".join(info["external_imports"]) or "none")
        for issue in info["discovery_issues"]:
            print("Discovery warning:", issue)
        print(*report["plan"], sep="\n")
        if "context" in report and not args.share_source:
            print("Local model input preview:", json.dumps(report["context"], indent=2))
        for entry in report.get("diagnoses", []):
            print(f"Diagnosis ({entry['site']}): {entry['diagnosis']}")
        for graph in report.get("dependencies", []):
            for name, peers in graph.items():
                if peers:
                    print(f"{name} imports from {', '.join(peers)}")
        for batch in report.get("coordination", []):
            for name, keys in batch["assignments"].items():
                print(f"Editor for {name}: {', '.join(keys)}")
            if batch["conflicts"]:
                print("Conflicting sites:", ", ".join(batch["conflicts"]),
                      "| unique passing trial:", batch.get("winner") or "none")
        runs = [("Baseline", report.get("baseline"))]
        for i, trial in enumerate(report["trials"], 1):
            runs.append((f"Trial {i}", trial["result"]))
            if "checks" in trial:
                runs.append((f"Trial {i} with fixed cases", trial["checks"]))
        if "challenge" in report:
            evidence = report["challenge"]
            print("Challenge:", evidence["verdict"])
            for case in evidence.get("cases", []):
                print(case["id"], case["args"], "expected", case["expected"])
            for row in evidence["faults"]:
                print(row["fault"], row["status"], *row["caught_by"])
            if not report["trials"]:
                runs.append(("With new tests", evidence.get("result")))
        if "regression" in report:
            runs.append(("With new check on original", report["regression"]["before"]))
        runs.append(("Confirmation", report.get("confirmation")))
        for label, result in runs:
            if result:
                print(f"{label}: {len(result['ids'])} tests | {len(result['skipped'])} excluded |",
                      "passed" if result["passed"] else "failed", *result["failures"][:5])
                if "called" in result:
                    print("New code called in:", ", ".join(result["called"]) or "none")
                    if result["unused"]:
                        print("Untested modules:", ", ".join(result["unused"]))
        print("Status:", report["status"])
        if report["patch"]:
            print(report["patch"], end="")
    return int(report["status"] not in ("preview", "passed", "review"))


if __name__ == "__main__":
    raise SystemExit(main())
