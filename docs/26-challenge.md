# What did the tests miss?

A shipping calculator passes its tests. Twelve items fit exactly into two
boxes of six, and a box with zero capacity raises an error. Would the same
tests catch a calculator that **always rounds down**?

    python -m examples.edges

Run this free [example](../examples/edges.py) from the repository root.
Two scripted writers propose the feature and the cases separately.
OriginMind executes real Python tests in disposable project copies.

| Order | Correct count | With rounding down | What we learn |
| --- | --- | --- | --- |
| 12 items, 6 per box | 2 | 2 | Both implementations pass. |
| 13 items, 6 per box | 3 | 2 | The extra item exposes the mistake. |

The useful evidence is a change in the test result. The original suite
passes on the faulty version. The expanded suite fails on that same
version and passes on the correct one.

## Follow the agents

| [One feature, many modules](25-features.md) | With a challenge |
| --- | --- |
| The feature writer proposes two cooperating files. | An independent test writer gets the behavior contract, function name and parameter names. |
| The runner confirms both files were called. | A reviewer checks inputs and builds standard Python tests locally. |
| The verifier repeats the suite on a clean copy. | The challenger first introduces temporary faults and asks which tests notice them. |

The test writer receives no function body, existing tests or previous
outputs. For the order above, it might propose this data.

    {"args": [13, 6], "expected": 3}

The reviewer turns that into a call to the selected function.

    self.assertEqual(subject(13, 6), 3)

Only the local template supplies Python statements, imports, test names
and paths. The model can also request a check for `ValueError`.

## Read the evidence

The challenger changes one expression at a time. This technique is called
**mutation testing**. The current rules shift an inclusive comparison to
an exclusive one or vice versa, swap addition and subtraction, and replace
rounding up with rounding down. At most three variants are tried.

| Report status | Meaning |
| --- | --- |
| `already caught` | The original tests failed on this variant. |
| `newly caught` | The original suite passed. Only new assertions failed on the variant. |
| `survived` | Both suites passed. The change may need another case or be equivalent for valid inputs. |
| `inconclusive` | Discovery changed or failures could not be attributed to the new assertions. |

A disagreement on the **unmodified** implementation blocks that draft.
With another feature attempt available, the writer can
[repair the code against the same tests](27-repair.md).
Review the contract, expected value and implementation together. Either
writer could be wrong. A passing test that detects no additional fault also
earns no patch. A detected gap proves the value of at least one case for
one simulated mistake. Other mistakes can remain.

For approval, the original implementation and expanded suite must pass
again in a fresh copy with the same test IDs and exclusions. During feature
generation, the runner also rechecks calls into every selected module.
The returned diff contains the generated test file and any approved feature
files. Temporary faults stay out of the diff.

## Try a local preview

Create a disposable sample with the implementation and the original two
tests. Run this once from the repository root. It stops if the folder exists.

    python -c "from pathlib import Path; from examples.edges import create; p = Path('../edge-demo'); p.mkdir(); create(p)"

    python -m app.project ../edge-demo --challenge packing.py:boxes --contract "For nonnegative integer units and positive integer capacity return the fewest whole boxes needed. Raise ValueError for nonpositive capacity. Include a full box and one item over." --run --json

Without `--run`, the command inspects the project. With `--run`, the
standalone preview requires a passing baseline and displays the proposed
model input. Use trusted projects only. Tests and temporary changes run
with your user permissions and can have side effects outside the copy.

## Optional live cases

With your own OpenAI key, add `--share-source` to the preview command
for one paid test request. The test request includes the contract, function
name and parameter names. Keep sensitive information out of these fields.
Look at `challenge.cases`, `challenge.faults`, `caught_by` and `confirmation`
in the JSON report. Only `review` produces a patch.

To challenge a new function during [feature generation](25-features.md),
add `--challenge packing.py:boxes` and `--contract "…"` to a feature command
that selects `packing.py`. Use a project with a failing test for the feature.
A combined live run can make one extra paid test request after a feature
passes its original suite. The code writer's `--attempts` limit excludes
that test request. Both writers share the run budget.

Choose a public top-level function with one to four required positional
integer arguments. Each of up to six cases uses distinct inputs. Arguments
and expected integers range from -10000 through 10000. The only supported
exception is `ValueError`. The runner refuses to overwrite an existing
test file. Functions without a supported fault may yield no demonstrated gain.

[Challenge logic](../app/challenge.py) · [Offline checks](../tests/test_challenge.py)

---

[Previous ← One feature, many modules](25-features.md) | [Field Guide](README.md) | [Next → Fix the code, keep the tests](27-repair.md)
