# Beyond the expression

A checkout repair can change the calculation inside a function. What if
the function doesn't exist yet? Start with a failing test that describes
how a caller will use it.

    python -m examples.packing

The [packing example](../examples/packing.py) uses a scripted writer and
real Python tests in temporary folders. No key is needed. The tests import
`boxes` and `Packer` from a module that doesn't exist yet.

| Earlier repair | New feature |
| --- | --- |
| Find a return expression in existing code | Name one new or existing Python module |
| Change how a function computes its answer | Add complete functions, classes and approved imports |
| Keep exactly the original test IDs | Also handle tests that couldn't load until the feature existed |
| Return a patch for review | Return a patch for review |

## Follow the agents

1. **Scout and tester** inspect the project and run its tests unchanged.
   The packing suite stops at an import error. If the suite already passes,
   the run ends without asking a model for code.
2. **Feature writer** proposes a short summary and source. For 13 items
   in boxes of 6, two boxes leave one item behind. The writer uses
   integer division and adds one box for any remainder. This keeps the
   count exact even above `2**53` items. It guards against zero or
   negative capacity. Each `Packer` stores its own capacity and calls the
   same function from `count`.
3. **Definition reviewer** parses the proposal into Python's syntax tree.
   It checks each import, name, call and statement before any trial. For
   example, `ceil` is allowed and `open` is rejected.
4. **Module editor** reuses matching imports, places new ones after any
   module docstring and leading imports, then appends the definitions.
   The original project stays in place. The tester runs the candidate
   in a temporary copy.
5. **Feature verifier** checks the evidence. The import error must give way
   to tests from that file. All previously loaded tests must still be
   present, with the same exclusions. A fresh copy must pass again with
   identical test IDs. If the project snapshot changed, the run stops.

Try using only `units // capacity` in the scripted proposal. The exact multiple
still works, but the partial box test fails. No patch is returned.
The [review tests](../tests/test_definitions.py) show a second proposal
using that feedback to correct the calculation.

## Try a trusted project

Write the tests first. To reproduce this example in an empty directory
called `../shop`, run this once from the OriginMind root.

    python -c "from pathlib import Path; from examples.packing import create; p = Path('../shop'); p.mkdir(); create(p)"

Inspect the project and preview the local request with the baseline results.

    python -m app.project ../shop --feature "Use integer division and one extra box for any remainder in boxes(units, capacity). Raise ValueError for nonpositive capacity. Add Packer(capacity) with count(self, units) calling boxes." --module packing.py --run --json

Without `--run`, only inspection takes place. With `--run`, trusted project
code and any accepted candidate run with your local permissions. Temporary
copies protect the checkout from routine edits. They cannot contain hostile
code or prevent side effects outside the copy.

For a paid OpenAI proposal, review the preview, configure your own key
and append `--share-source` to the command. The request includes your
brief, module path, up to 15 existing definition names, up to three shortened
failure labels and allowed operations. It omits existing function and test
bodies. Keep private information out of names and briefs.

The default is one proposal. With `--attempts 2` or `--attempts 3`, a failed
trial can send failure labels and up to 600 characters of the earlier
proposal back to the writer. Each request can incur a charge. Invalid
proposals stop before execution. Declines and repeat changes stop the loop.
Replace `--json` with `--patch` on a paid run to print only a confirmed diff
on standard output. Review it before applying it.

## Scope

Choose a relative path such as `shop/packing.py` in an existing directory.
The editor adds up to five top-level definitions in one module. It supports
plain positional arguments, arithmetic, conditions, assignments, instance
fields, methods and a small selection of functions from `math` and
`statistics`. See the [review rules](../app/definitions.py) for the list.
Existing names, test files, arbitrary dependencies, decorators, inheritance
and loops are out of scope. Tests can only establish the behavior they cover.

---

[Previous ← One problem, many files](23-coordination.md) | [Field Guide](README.md) | [Next → One feature, many modules](25-features.md)
