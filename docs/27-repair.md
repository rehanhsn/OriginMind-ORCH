# Fix the code, keep the tests

A shipping calculator charges for two boxes when an order needs three.
The independent test writer catches the mistake. What should the
orchestrator let the implementation agent change?

    python -m examples.repair

The [free example](../examples/repair.py) uses scripted proposals and
executes real Python tests. Its first draft rounds down. Watch what
happens when an order grows from 12 to 13 items.

| Check | First draft | Repair |
| --- | --- | --- |
| 12 items, 6 per box | 2 boxes | 2 boxes |
| Zero capacity | Raises `ValueError` | Raises `ValueError` |
| 13 items, 6 per box | **2 boxes** | **3 boxes** |
| Independent tests | Four generated cases | Same four cases |
| Decision | Send the failure back | Check test strength and confirm |

The first two rows explain why the original suite passed. The third row
explains why the first proposal still needed work.

## Follow the repair

1. **Feature writer** proposes the box counter and shipping calculator.
   The reviewer checks the proposal, and both original tests pass in a copy.
2. **Test writer** receives the contract, function name and parameters.
   It creates the cases once. A local template renders a test file, which
   the runner keeps in memory for the rest of the run.
3. **Verifier** runs the expanded suite. The counterexample is
   `boxes(13, 6)`, expected to return `3`. Only a disagreement confined
   to the generated cases can start this repair.
4. **Feature writer** receives the contract, the function name and up to
   three failed inputs with their expected results, alongside the normal
   retry context. It must propose the full implementation again. The
   editors always start from the original project.
5. **Reviewer** checks the original suite again. The discovered test IDs,
   exclusions and challenged function's parameter names must match the
   first version that passed the original tests. The same generated test
   file runs against the repair.
6. **Challenger** temporarily reintroduces mistakes. Subtracting the remainder box
   instead of adding it still passes the original suite, but the frozen case for
   13 items catches it.
   At least one new assertion must catch a fault the old suite missed.
7. **Verifier** repeats the expanded suite in a clean copy, checks the
   source snapshot and returns one diff for review. It includes both
   modules and the original generated test file.

## What stays fixed?

The implementation agent can propose definitions in the selected source
modules. It cannot select the test file, change an expected value or ask
for easier cases. Existing project tests stay in the original snapshot.
The runner rejects a staged project that changes its Python or JSON files
during testing.

A contract can still be ambiguous, and a generated expectation can be
wrong. Review both the contract and the diff. A repair that satisfies a
few inputs may still fail on others.

## Try it on a trusted project

From the repository root, create a fresh fixture with the original tests
and no implementation. This command stops if the directory already exists.

    python -c "from pathlib import Path; from examples.edges import create; p = Path('../repair-demo'); p.mkdir(); create(p, implemented=False)"

Preview a request without calling a model.

    python -m app.project ../repair-demo --feature "In packing.py implement boxes(units, capacity) with integer division and one extra box for a remainder. In shipping.py add Shipping(capacity, rate) with fee(self, units) calling boxes and charging per box." --module packing.py --module shipping.py --challenge packing.py:boxes --contract "Return the fewest whole boxes for nonnegative integer units and positive integer capacity. Raise ValueError for nonpositive capacity. Include a partial box." --run --json

For a paid run with your own key, append `--share-source --attempts 2`.
The feature request and independent test request follow the sharing rules
in [One feature, many modules](25-features.md) and
[What did the tests miss?](26-challenge.md). A repair also shares the
failed examples described above. Keep private data out of the inputs.
Use only trusted projects. The tests run with local user permissions.

| Code proposal limit | Maximum code requests | Maximum test requests |
| --- | ---: | ---: |
| Default | 1 | 1 |
| `--attempts 2` | 2 | 1 |
| `--attempts 3` | 3 | 1 |

Both writers share the usage budget. Earlier code retries count toward the
same limit. Repeating an identical change, declining a proposal, failing
validation or running out of attempts stops the loop. A standalone
challenge checks existing code without rewriting it.

In the JSON report, compare `trials[].result` (original suite) with
`trials[].checks` (expanded suite), then inspect `repair.failed_cases`
on a rejected trial and `confirmation` on the final candidate. Only
`review` returns a patch. No failed draft is applied to the checkout.

[Project runner](../app/project.py) · [Case review](../app/challenge.py) · [Repair tests](../tests/test_repair_loop.py)

---

[Previous ← What did the tests miss?](26-challenge.md) | [Field Guide](README.md) | [Next → From checkout to package](28-package.md)
