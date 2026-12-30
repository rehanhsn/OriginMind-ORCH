# One feature, many modules

A customer orders 13 items. Each box holds six, and each box costs four
dollars to ship. How much should checkout charge?

    python -m examples.shipping

This free [shipping example](../examples/shipping.py) starts with five
real tests, a scripted writer and no implementation. Look for the edit
order, which files the tests called and the combined patch.

| One module | Connected modules |
| --- | --- |
| The writer proposes definitions in one file. | One proposal assigns definitions and imports across two to four files. |
| The reviewer checks Python syntax and names. | It also checks dependencies and calls between files. |
| One editor stages the change. | Each editor stages its part in dependency order. |
| Two runs must agree on the test results. | Both runs must also call new code in every selected file. |

## Trace one order

The test asks for `Shipping(6, 4).fee(13)`. Follow the call down the table.

| File | Responsibility | Result |
| --- | --- | --- |
| `test_shipping.py` | Request a quote for 13 items | Expect $12 |
| `shipping.py` | Call `boxes(13, 6)` using the stored capacity | Wait for a box count |
| `packing.py` | Use integer division and add one box for the remainder | 3 boxes |
| `shipping.py` | Multiply the count by the rate | $12 |

The dependency runs in one direction. Packing can count boxes without
knowing anything about shipping prices. The reviewer puts packing first
even if the writer lists shipping first.

## How a patch earns review

1. **Scout and tester** run the original suite. A missing import prevents
   the shipping tests from loading. If the suite already passes, work stops
   before a model request.
2. **Feature writer** proposes all files together. A single request gives
   the writer a chance to agree on function names and arguments across files.
3. **Definition reviewer** checks every requested path appears exactly once.
   It applies the [Python rules](24-definitions.md), resolves imports against
   proposed public definitions and checks positional argument counts.
   Disconnected files, unknown symbols and circular imports stop the run.
4. **Module editors** stage the complete change in memory. The tester runs
   the whole project in a temporary copy. A failed trial can send feedback
   to the writer. A retry starts from the original files.
5. **Verifier** preserves existing test IDs and exclusions and requires
   real tests from previously blocked test files. It checks calls to new
   functions or methods in every selected file. A second clean copy must
   pass the same checks. A changed project snapshot stops publication of
   the patch.

### How a passing suite can still fall short

Imagine the only test checks that `Shipping(6, 4).rate` is four. The
constructor runs, but `boxes` never does. The test passes. The report lists
`packing.py` under `unused`, so the verifier withholds the entire patch.

The call check observes function entries on the test runner's main thread
during the suite, after discovery. Calling one generated method in each
file is the minimum. This cannot establish full line coverage or guarantee
that every branch is correct. See the [failure cases](../tests/test_feature.py).

## Try a local preview

From the OriginMind root, create a fresh fixture once. The command stops if
the directory already exists.

    python -c "from pathlib import Path; from examples.shipping import create; p = Path('../shipping-demo'); p.mkdir(); create(p)"

Use the same brief and selected files as the example.

    python -m app.project ../shipping-demo --feature "In packing.py add boxes(units, capacity) for nonnegative integer units and integer capacity using integer division and one extra box for any remainder. Reject nonpositive capacity with ValueError. In shipping.py import boxes and add Shipping(capacity, rate) with fee(self, units) charging rate per box." --module packing.py --module shipping.py --run --json

Repeat `--module` for two to four new or existing source files in existing
directories. For `src/shop/packing.py`, the import name is `shop.packing`.
Use absolute imports such as `from shop.packing import boxes`. Share only
new public definitions between selected modules. The editor adds code and
preserves existing definitions.

Without `--run`, the command inspects files only. With `--run`, use trusted
projects. Tests and candidate code run with your user permissions. Temporary
copies do not prevent side effects outside the project.

## Optional live generation

Read the local preview first. With your own OpenAI key configured, append
`--share-source` to request one paid proposal. The model receives the brief,
paths, import names, up to six definition names per file, up to three short
failure labels and allowed operations. Existing source bodies and test
bodies stay local. Avoid private data in names and briefs.

With `--attempts 2` or `--attempts 3`, retries also include up to 160
characters of the previous proposal per file. Each request may incur a
charge. The request limit is 4096 bytes. Keep features small. Declines,
invalid proposals and repeated changes stop the loop.

In JSON, inspect `dependencies`, each trial's `called` and `unused` lists,
and `confirmation`. Only `review` returns the combined diff. Replace
`--json` with `--patch` to print only that diff on standard output. The
runner leaves your checkout unchanged.

[Feature coordinator](../app/feature.py) · [Project runner](../app/project.py)

---

[Previous ← Beyond the expression](24-definitions.md) | [Field Guide](README.md) | [Next → What did the tests miss?](26-challenge.md)
