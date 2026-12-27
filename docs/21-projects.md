# A checkout of its own

Free shipping starts at $50. The checkout charges $5 on an order of
exactly $50. How can the agents show that a proposed change fixes it
without changing your files?

    python -m examples.project

The [example](../examples/project.py) creates a small project with three
real tests. One checks the threshold. The others check the prices just
below and above it. Look for the failed test, a passing trial and a second
passing run in a fresh copy. The last line confirms the source stayed intact.

    -    return 0 if total > 50 else 5
    +    return 0 if total >= 50 else 5

## Follow the handoffs

| Agent | What it does | Evidence you can inspect |
| --- | --- | --- |
| Scout | Reads Python syntax and maps files, imports and test locations | Inventory and plan |
| Tester | Runs the existing unittest suite on the original snapshot | Baseline test IDs, exclusions and failure types |
| Repairer or editors | Propose individual boundary fixes or one requested edit per file | Each candidate gets a fresh test run |
| Reviewer | Checks the same tests ran and exclusions stayed unchanged | Confirmation run and a unified diff for review |

The [coordinator](../app/project.py) uses OriginMind's agent registry.
It runs locally without an API key. The user selects the scope. The
agents decide which supported comparison to change by testing candidates.

## Point it at a trusted project

Run these from OriginMind. Replace the directory with a path to your project.

    python -m app.project ../shop --json
    python -m app.project ../shop --run
    python -m app.project ../shop --fix shipping.py:fee --run

The preview reads files without importing project modules. Review the
inventory first. The second command runs the current tests without proposing
changes. The third runs a baseline and tries a repair only if a test fails.

**Only run projects and edits you trust.** Each suite starts in a disposable
directory with a minimal environment and no inherited API keys. Tests and
imports still execute with your operating-system permissions. They can
access the network, read absolute paths, write outside the copy or spawn
other processes. Use a separate restricted environment for unfamiliar code.

### Let the repairer propose a boundary change

Choose one top-level function using `file.py:function`. The repairer
tries each supported comparison separately, switching between strict
and inclusive comparisons. It considers up to four comparison sites.
It leaves nested functions alone. If two candidates pass, the result is
ambiguous and the runner withholds the patch.

### Give editors an exact change

    python -m app.project ../shop --edit shipping.py "total > 50" "total >= 50" --run

Repeat `--edit FILE OLD NEW` for up to four distinct existing source
files. Use forward slashes and project-relative paths. The old text must
occur exactly once. Each editor works from the same snapshot. The whole
change is tested together. The runner rejects test files, duplicate
targets, missing paths and invalid Python.

## Read the decision

Use `--json` for per-run results or `--patch` for a confirmed diff alone.
The runner never applies or commits the diff. Review the business rule,
the tests and any surrounding code before accepting the change. Passing
tests can miss an incorrect implementation if coverage is incomplete.

| Status | Meaning |
| --- | --- |
| Preview | No project code ran |
| Passed | The baseline passed and no requested repair was necessary |
| Review | One candidate passed, passed again and matched the current source snapshot |
| Rejected or ambiguous | No unique confirmed change. No patch returned |
| Failed | Baseline tests failed without a repair request |

Exit 0 indicates a successful preview, passing run or review patch.
Exit 1 indicates unresolved work or a requested patch that was unavailable.
Exit 2 covers invalid inputs and runner errors. Exit 3 indicates a timeout.
The default timeout is 180 seconds per suite. Set `--timeout` to 1–300.

## Scope of this runner

- The [snapshot](../app/project_files.py) uses the current directory contents,
  including eligible uncommitted files. It stages Python and JSON files.
  Hidden entries, common build and dependency folders, and JSON files
  named with secret, credential or token are skipped. This filter cannot
  identify every sensitive file. Links and junctions in scope are rejected.
- Limits are 1,000 staged files, 1 MiB per file, 16 MiB combined and
  24 folder levels. Use UTF-8 source for edits.
- The [test driver](../app/project_tests.py) uses isolated Python with
  the standard library, project root and `src/`. It discovers `test*.py`
  at the root and includes a top-level `tests/` folder even without
  an initializer. It installs nothing. Third-party packages, other fixture
  formats and custom test commands may require a different runner.
- Empty or fully excluded suites cannot approve a patch. The runner checks
  staged Python and JSON files after each run and rechecks the original
  snapshot before releasing a diff.

[Project tests](../tests/test_project.py) · [Example source](../examples/project.py)

---

[Previous ← When reality disagrees](20-runtime.md) | [Field Guide](README.md) | [Next → From report to repair](22-bugs.md)
