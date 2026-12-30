# Which repair should run first?

The cart charges $5 for shipping on a $50 order. The receipt agrees.
Shipping should be free. How many files need a fix if only one test fails?

    python -m app project-routing --case checkout
    python -m app project-routing --case checkout --json

## Why does the first edit fail?

The first edit fixes the cart. Now the cart and receipt disagree. Fixing
only the receipt causes the same problem. The third trial changes both,
and a separate test checks that a $49.50 order still pays for shipping.

| Policy | What it tries after a failure | Checkout outcome |
| --- | --- | --- |
| First | The first proposed edit | Blocked |
| Together | All proposed edits in one copy | Verified in one trial |
| Search | Each edit alone, then the whole set, stopping at the first pass | Verified in three trials |
| Routed | Choose a policy before trying any edits | Chose search and took three trials |

The [router](../app/routing.py) sees two numbers. One proposed file
means try the first edit. For several files, one failure suggests search
and several failures suggest trying all edits together. Every policy keeps
the original when its tests pass. The router sees neither the project
name nor the grading test. It chooses how to try supplied edits. It does
not generate them or learn from these scores.

## What does a passing result prove?

    python -m app project-routing

| Policy | Verified | Missed | Blocked | Patch trials | Files selected |
| --- | ---: | ---: | ---: | ---: | ---: |
| First | 3 | 1 | 2 | 4 | 2 |
| Together | 4 | 2 | 0 | 4 | 7 |
| Search | 5 | 1 | 0 | 8 | 6 |
| Routed | 5 | 1 | 0 | 6 | 6 |

A **blocked** policy found no candidate that passed the original tests
with the same test IDs and skips. Once all policies have chosen, the
grader reruns the original tests with an additional test in a fresh copy.
A **missed** result passed the visible suite and failed that final run.
A **verified** result passed both, including an unchanged project.

The six [cases](../app/project_cases.py) use two OriginMind modules and
small shopping examples. The wording case introduces a length error into
a copy of the recognizer. Discovery starts correct. Checkout and shipping
need two files. Receipt needs just one. Editing both in that case would
give a $49.50 order free shipping.

Try `--case rounding`. Two tests pass for full boxes and invalid capacity.
Every policy stops there. The grader orders 13 items in boxes of six.
Charging for two boxes misses the third. The extra test can reveal this
mistake, but it cannot trigger a retry or influence the choice.

The comparison runs 22 suites. It shares identical trials within a case,
so each policy gets credit for the work it would need on its own.
Trials exclude the baseline and grading runs. Files count selected edits,
including misses. These counts say nothing about latency or API spending.

## What happened on a real change?

From a checkout with Git history, run the [replay](../tools/replay_routing.py).

    python tools/replay_routing.py

It reads the [earlier code](https://github.com/rehanhsn/OriginMind-ORCH/tree/241b16fe45afd6a1ff55fadf43d4e8eba121c563)
and the [two revised modules](https://github.com/rehanhsn/OriginMind-ORCH/commit/34496a4d3cc86378c05219568d674685335624c9)
without switching branches. It runs 61 existing tests from five test
modules plus one regression. The word “or” belongs to the requested
action “show or hide map.” The old router treats it as a warning.

Only the added regression fails. Search tries the critic, then the router,
then both. The pair passes all 63 checks including an independent case
where “Possibly” really does signal uncertainty. Together gets there in
one trial. This replay uses known edits from one repository. It is separate
from the six cases above and cannot establish performance on other projects.

## How can I compare edits in my own project?

Use a trusted, standard-library Python project with discoverable
`unittest` tests. Put a separate grading test outside the project.
For a shop where `fee` charges $5 below $50, save this as `probe.py`
beside the `shop` directory.

```python
import unittest
from shipping import fee


class ShippingProbe(unittest.TestCase):
    def test_just_below(self):
        self.assertEqual(fee(49.75), 5)
```

    python -m app project-routing --project shop --edit shipping.py "total > 50" "total >= 50" --holdout probe.py --run --json

Supply one to four `--edit FILE OLD NEW` arguments, each for a distinct
source file with one exact match. Order matters for first and search.
The [runner](../app/project_files.py) stages Python and eligible JSON
files in temporary copies and never applies a patch to the checkout.
The tests, proposed code and probe execute with your account's permissions.
Temporary directories provide no security sandbox. Only use trusted inputs.
The default timeout is 30 seconds per suite.

[Comparison](../app/project_routing.py) · [Tests](../tests/test_project_routing.py)

---

[Previous ← When should a writer leave a hint alone?](34-wording.md) | [Field Guide](README.md) | [Next → What did this run cost?](36-run-metrics.md)
