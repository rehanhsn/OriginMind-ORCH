# One problem, many files

An order of $50 qualifies for free shipping. The cart shows a $5 fee and
the receipt charges $55. Fixing only the cart would give the customer
two different answers. How do we check the whole change?

## Watch two proposals compete

    python -m examples.checkout

This [offline example](../examples/checkout.py) uses scripted proposals,
a temporary checkout and real Python tests. Neither proposal edits the
original directory.

| Candidate | Cart waives shipping at | Receipt waives shipping at | Existing tests |
| --- | ---: | ---: | --- |
| First | $49 | $50 | Fails below the threshold and disagrees with the receipt |
| Second | $50 | $50 | All three pass |

The reviewer selects the second combination. The example also adds a
test for the cart at $50. It must fail against the old function and pass
with the complete change.

## Who makes each decision?

1. **Scout and tester** take a snapshot and reproduce the bug using
   the project's existing unittest suite. A passing baseline stops the run.
2. **Locator** gives each relevant module a chance to supply one site
   before filling the remaining slots. It exposes up to five expressions.
   Fewer than two relevant files stops the coordinated request.
3. **Coordinator** asks the model for one shared diagnosis and a set
   of edits identified by site ID. Each paid attempt is one model call.
   The model cannot supply file paths, commands or executable test bodies.
4. **File editors** work locally from the same snapshot. Each handles
   one source file. Within a file, edits run from the end toward the
   beginning so earlier positions stay valid.
5. **Tester and reviewer** compare complete alternatives on fresh copies.
   They check test identities, exclusions and the unchanged original
   snapshot. Only a uniquely verified change is returned for review.

## What counts as a conflict?

Equivalent edits at the same site collapse into one. Different expressions
for the same site remain alternatives. The [coordinator](../app/coordinate.py)
enumerates at most four combinations. Larger sets stop before trial.
If two combinations pass, the result is ambiguous and no patch is released.
New model-suggested tests cannot break that tie.

Edits to different files can also disagree about behavior. Existing tests
must catch that disagreement. If no combination passes, a further authorized
attempt receives the previous choices and failed test labels. Repeated
plans, invalid replies and exhausted budgets stop the loop.

## Inspect a trusted project

Run from OriginMind with a trusted local Python project in place of
`../shop`. Python tests execute with your operating-system permissions.
Temporary staging does not contain hostile code.

    python -m app.project ../shop --bug "Cart and receipt should waive shipping at 50" --coordinate --run --json

Inspect `context` locally. The packet contains the bug report, selected
failure labels, relative paths, function names, line numbers, expressions
and eligibility for a one-argument check. Only proceed if you have
permission to share those details with OpenAI. The next command rebuilds
the packet from fresh tests and the current files.

    python -m app.project ../shop --bug "Cart and receipt should waive shipping at 50" --coordinate --run --share-source

One paid proposal is the default. Use `--attempts 2` or `--attempts 3`
to allow further proposals after failed trials. Add `--json` to inspect
the assignments, conflicting sites, per-trial expressions and winning
trial number. Use `--patch` instead to print only a verified unified diff.
The [project runner](../app/project.py) never applies the patch.

## Prove that the new tests matter

For a supported one-argument function in a root module, the model may
provide one integer input and expected integer result per edited file.
Python renders the assertions into a new `test_originmind_regression.py`.
An existing file with that name is protected.

Each generated assertion must fail on the original snapshot while the
existing failure list remains unchanged. All original and new tests must
then pass together on a clean copy. A redundant test, an incorrect
expectation or a missing test blocks the patch.

In a live checkout run the model changed both strict comparisons to
inclusive ones and proposed two cases. The original code failed both
new assertions. All five tests passed on the combined patch. The
deliberate conflict above was a separate offline experiment.

This mode supports two to four Python source files and up to six proposed
edits per attempt. It uses the [expression restrictions](22-bugs.md)
from the single-file workflow. It cannot add general functions, redesign
interfaces or resolve arbitrary Git merge conflicts.

[Coordination tests](../tests/test_coordinate.py) · [Example source](../examples/checkout.py)

---

[Previous ← From report to repair](22-bugs.md) | [Field Guide](README.md) | [Next → Beyond the expression](24-definitions.md)
