# Did the instruction change?

The player needs to save a document with S. Should we rewrite
“To store the document, press S.”? What if the hint says “Ctrl+S”?

Try both from the repository root with Python 3.10 or newer. These
commands run offline in the v0.5.0 development checkout.

    python -m app unseen --case store-valid
    python -m app unseen --case store-invalid

| Question | Press S | Press Ctrl+S |
| --- | --- | --- |
| Does “store the document” express the requested action? | Yes | Yes |
| Does the entire instruction require just S? | Yes | No |
| What happens? | Keep the writer's words | Review and rewrite |

## How does an agent know what to keep?

    python -m app run --key S --action "save document" --draft "To store the document, press S." --trace

Read the plan before the result. The profile sees a missing literal phrase.
The [meaning check](../app/meaning.py) tries equivalent **whole actions**
inside the [sentence patterns](../app/wording.py). The trace names the
matched form and both actions. Strategy A returns the original text.

The vocabulary covers saving a document, refreshing a page, toggling a
map, selecting the final row and dismissing an alert. “Store” and “save”
are interchangeable here for a document. The rule says nothing about
storing credentials or saving a game.

The key must match exactly, including case. Check the original length
before matching. A question, extra press, modifier or second command
cannot disappear during comparison. If no pattern fits, the normal
review plan still applies, including its step limit.

## Did checking meaning make the answer more accurate?

    python -m app unseen --meaning --templates
    python -m app unseen --meaning
    python -m app unseen --pairs --templates
    python -m app unseen --pairs

| Scripted set | Routing rule | Valid kept | Invalid kept | Final correct | Steps |
| --- | --- | ---: | ---: | ---: | ---: |
| Seven new pairs | v0.4.0 templates | 0/7 | 0/7 | 14/14 | 44 |
| Seven new pairs | Meaning | 6/7 | 0/7 | 14/14 | 30 |
| Nine original pairs | v0.4.0 templates | 8/9 | 0/9 | 18/18 | 42 |
| Nine original pairs | Meaning | 9/9 | 0/9 | 18/18 | 40 |

Final accuracy stayed the same. The change saved rewrites. Steps count
agent actions and exclude time spent choosing a strategy. Try
`--case unlisted-valid` to see the remaining miss. “Bring up the menu”
is valid for “show menu,” but the vocabulary does not cover it.

## Who checks the checker?

The [fixtures](../app/unseen_cases.py) carry human-readable expected
decisions. The router never sees those labels. The evaluator uses them
when grading the original drafts, even if the meaning check disagrees.
For newly generated text without a label, the evaluator shares the
router's meaning rules. That score alone cannot validate the rules.

In the [recorded comparison](37-live-routing.md), the grader rejected
“F1: Show or hide map.” The new check accepts the capital letter and
period. Strategy D still enforces its two exact formats and can withhold
that same answer. A correct instruction can fail a formatting requirement.

These pairs helped shape the rules. To test generalization, write new
pairs and label them before looking at the routing decisions.

[Tests](../tests/test_meaning.py) · [Previous ← Live routing](37-live-routing.md) · [Field Guide](README.md) · [Next → Confidence](39-confidence.md)
