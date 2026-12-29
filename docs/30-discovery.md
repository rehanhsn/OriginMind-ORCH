# The test that never ran

Imagine a shipping project with two test files. The price test passes.
The boundary test fails. Yet the command reports success. How?

```text
shop/
    test_price.py
    tests/
        unit/
            test_boundary.py
```

The Scout saw both files. Python's unittest discovery skipped the nested
`unit` directory because it had no `__init__.py`. Repeating the run gave
the same answer every time. The missing evidence was which files actually
contributed tests.

## Try the checks

With a checkout of 0.2.0 or newer, run these from the repository root. Replace
`../shop` with a path to a project you trust.

    python -m app doctor
    python -m app doctor ../shop
    python -m app project ../shop --run --json

After installing that build, use `originmind` in place of `python -m app`.
The first two commands work offline without an API key. Only the last
command executes the project's code. Temporary copies run with your user
permissions.

| Check | What it tells you | What to do if it fails |
| --- | --- | --- |
| Routing | Each of the four task groups has valid counts for every strategy. | Restore a known good profile. To regenerate it, run `python -m app.routing_eval --refresh` in the checkout or `python -m originmind.routing_eval --refresh` after installation. This overwrites the active training profile. |
| Examples | Five bundled JSON files can be read. | Restore the files or reinstall the package. |
| Storage | A temporary write succeeded at the data directory or its nearest existing parent. | Set `ORIGINMIND_HOME` to a writable directory. |
| Runner | A built-in two-test suite reported exactly the expected failure. | Check temporary storage and permission to start Python. |
| Discovery | The optional project path has candidate test files in a supported layout. | Read the file-specific advice. No project modules are imported by this check. |

The storage probe creates no persistent state. It cannot guarantee that a
specific existing database is writable. External imports are warnings.
The isolated runner uses the standard library, the project root and
`src/`. It does not install dependencies.

## From missing evidence to a real failure

1. In the example, the layout check names `tests/unit/__init__.py`.
   The top-level `tests/` directory can stand alone. Nested packages need
   their initializers. Duplicate module names across the two discovery
   roots can also hide tests.
2. Review the suggested change. Adding a package initializer can change
   how imports resolve. OriginMind leaves that decision to the developer.
3. With the empty initializer in place, rerun the suite. Both tests now
   run. The failing boundary test is the first useful result.
4. Even with a valid layout, a custom `load_tests` hook can skip a file.
   Before accepting a passing suite, the runner checks that each
   `test*.py` file containing a conventional `test` function or method
   contributed a test case. A gap stops the run without a patch.

This is a file-level check for ordinary unittest projects. A passing
result cannot prove that every method ran or that every edge case was
covered. Projects using dynamic suites, re-exported test classes or
other naming conventions may need a different runner.

## Automate the decision

`originmind doctor ../shop --json` returns `ok`, `version`, `python` and
`checks`. Each check has a name, status and message. An error returns
exit code 1. Warnings alone return 0. A healthy layout is a preview.

For `originmind project ../shop --run --json`, distinguish a failing
assertion (exit 1) from a stopped run. A discovery problem returns exit
2 with a report like this one.

```json
{
  "status": "stopped",
  "error": {
    "kind": "discovery",
    "message": "tests/unit/test_boundary.py needs tests/unit/__init__.py for unittest discovery"
  },
  "patch": ""
}
```

A timeout returns exit 3 and `error.kind` of `timeout`. Other stops use
`project`, `model` or `storage`. Argument parsing errors still use standard
command-line help on stderr. Review a diff only when the status is
`review` and the patch is present.

[Regression tests](../tests/test_doctor.py) · [Diagnostics](../app/doctor.py)

---

[Previous ← First public release](29-release.md) | [Field Guide](README.md) | [Next → When does a critic help?](31-review.md)
