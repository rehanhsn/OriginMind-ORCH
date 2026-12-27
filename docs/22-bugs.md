# From report to repair

“Orders of exactly $50 should ship for free but are charged $5.”

The report tells us what went wrong. It doesn't name a file or function.
Which line should the team change, and what would prove the fix works?

## Watch a plausible fix fail

    python -m examples.diagnose

The [offline example](../examples/diagnose.py) uses two scripted proposals
and runs the shipping project's real unittest suite. It does not need a key.

| Step | What the agents learn |
| --- | --- |
| Baseline | The $50 test fails. The $49 and $51 tests pass. |
| First proposal | Lowering the threshold to $49 fixes the original failure but gives away shipping at $49. |
| Feedback | The next attempt sees the rejected expression and the failed $49 check. |
| Second proposal | Using `total >= 50` passes all three checks. |
| Review | A new copy passes the same three tests. The original stays untouched. |

## Follow the handoffs

1. **Scout and tester.** [Inspect a trusted project](21-projects.md)
   and reproduce the failure in a temporary copy. Passing baselines stop
   here without an API request.
2. **Locator.** Parse the source locally. Rank expressions using imports
   from failing test modules and words shared with the report or failures.
   Give up to five relevant sites short IDs such as `s1`.
3. **Diagnostician.** With explicit sharing enabled, the model selects a
   site, explains the cause and generates a replacement expression.
   It can decline when none of the sites supports the requested repair.
4. **Editor.** [Validate the proposal](../app/bug.py) against the local
   site list. Rebuild the expression from its parsed syntax. The model
   cannot select a new path, edit a test, add an import or issue commands.
5. **Tester and reviewer.** Try the change in a new copy. The
   [coordinator](../app/project.py) requires the original test IDs and
   exclusions, then a second clean pass and an unchanged source snapshot.
   Only a verified diff reaches review. Nothing is applied automatically.

## Inspect the input before sharing

Run these commands from OriginMind. Replace `../shop` with the path to
a trusted Python project that uses the standard library and unittest.
Tests execute with your local permissions and can access files and the
network. Temporary staging protects against accidental editor changes.
It does not contain hostile code.

    python -m app.project ../shop --bug "Shipping should be free at exactly 50"
    python -m app.project ../shop --bug "Shipping should be free at exactly 50" --run --json

The first command inspects files without executing the project. The
second runs the baseline locally. On a reproducible failure, look under
`context` for the proposed input. This preview can include proprietary
source. Check the report, failed test IDs, relative paths, function names,
line numbers and expressions. Keep sensitive information out of all fields.
Name filters cannot reliably detect every secret.

## Request one live proposal

Only use this option when you have permission to share the selected
material with OpenAI. Use your own [local API setup](03-models.md).

    python -m app.project ../shop --bug "Shipping should be free at exactly 50" --run --share-source

The command rebuilds the preview from the current files and fresh tests.
The request includes up to three failure labels and five expression
sites. The runner omits test bodies, raw tracebacks, JSON fixtures and
absolute project paths. It uses the existing model adapter and usage
limits. One paid request is the default. No request is made if the suite
passes or no supported site is found.

Set `--attempts 2` or `--attempts 3` to permit more paid proposals after
failed trials. Each starts from the original snapshot with the previous
rejected expression and updated failure labels. The first verified trial,
a repeated proposal, a refusal, an invalid response or an API error stops
the loop. A failed confirmation withholds the patch. Use `--patch` to
print only a confirmed diff. Usage goes to standard error.

In one live run on the temporary shipping project, the model selected
`shipping.py`, function `fee`, and proposed the following change.

    -    return 0 if total > 50 else 5
    +    return 0 if total >= 50 else 5

The trial and confirmation each passed all three tests. The local meter
reported 228 input tokens and 41 output tokens, estimated at $0.0000433.
That single example is not a benchmark of model accuracy or future cost.

## Where the search stops

The first version considers short, single-line expressions assigned or
returned directly in top-level functions. It supports numeric and boolean
constants, arithmetic, comparisons and conditional expressions. It keeps
the same set of variable names and rejects calls, attributes, strings
and new statements. Code inside classes and nested branches, multi-file
changes and bugs without a reproducing test need another approach.
For a combined expression repair, see [One problem, many files](23-coordination.md).
Inspect the actual diff and decide whether the tests cover the business
rule before accepting it.

[Offline tests](../tests/test_bug.py) · [Project runner](../app/project.py)

---

[Previous ← A checkout of its own](21-projects.md) | [Field Guide](README.md) | [Next → One problem, many files](23-coordination.md)
