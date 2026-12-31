# When should a writer leave a hint alone?

“Tap F5 once to refresh page.” tells the player exactly what to do.
Change “once” to “twice” and the instruction is wrong. Should both
drafts go back to the writer just because they use the word “Tap”?

Try the pair from the v0.4.0 repository root. With the package installed,
replace `python -m app` with `python -m originmind`.

    python -m app unseen --case count-valid
    python -m app unseen --case count-invalid

| Decision | Tap F5 once to refresh page. | Tap F5 twice to refresh page. |
| --- | --- | --- |
| What does the old profile recommend? | Critic and verifier | Critic and verifier |
| Does the whole sentence describe one press? | Yes, “once” is allowed | No, “twice” adds a press |
| What runs? | Worker keeps the original draft | Critic, verifier, rewrite and recheck |
| What reaches the player? | Tap F5 once to refresh page. | Press F5 to refresh page. |
| Steps, including the draft | 1 | 5 |

## What counts as a match?

The [router](../app/routing.py) still calculates the strategy suggested
by the original training group. It also checks the whole draft against a
[small set of sentence patterns](../app/wording.py). The key must match
exactly, including case. The action must keep its words in order. The
entire hint must fit the character limit.

| Form | Example |
| --- | --- |
| Key first | Tap F5 once to refresh page. |
| Action first | To refresh page, press F5. |
| Action with key | Refresh page by pressing F5. |
| Key label | Refresh page (F5). |
| Prediction | F5 will refresh page. |
| Statement | End selects the final row. |

The last form supports a small list of verbs. For “select final row” the
rule allows “selects” and an optional “the” before “final row.”
The router never strips a modifier, a second instruction or a question
mark to make a sentence fit.

## Can I see the decision for my own draft?

    python -m app run --key F5 --action "refresh page" --draft "Tap F5 once to refresh page." --trace

Look for `profile_strategy` (D), `wording_match` (key first) and
`strategy` (A). The trace contains only `draft`. The wording check
happens during routing, so the step count excludes its processing time.
The strict verifier still accepts only its two original formats. This
route preserves the user's text without claiming it passed that verifier.

Try `--max-steps 1` with each draft. “Once” fits. “Twice” requires room
for five steps and stops before execution. The budget never changes which
wording the router accepts.

## How many rewrites did we avoid in v0.4.0?

The numbers below describe the published v0.4.0 package. On the current
checkout, add `--templates` to these commands to replay the original rules.

    python -m app unseen
    python -m app unseen --pairs

The evaluator compares the old profile and the new decision on the same
drafts. It grades the worker's original answer independently. A blocked
draft counts separately from a preserved answer.

| Scripted set | Correct deliveries before → after | Unnecessary rewrites before → after | Steps before → after |
| --- | ---: | ---: | ---: |
| [Eight goals](33-unseen.md), 32 drafts | 32 → 32 | 8 → 0 | 106 → 76 |
| Nine pairs, 18 drafts | 18 → 18 | 9 → 1 | 72 → 42 |

No incorrect draft passed through unchanged in either set. These are
regression examples, including cases used to design the rules. They
cannot establish general language understanding or live model performance.

## What did the templates miss?

    python -m app unseen --case synonym-valid

“Use F12 to store the document.” is a valid way to describe “save document”
in this example. The v0.4.0 router has no rule equating “store” with “save,”
so it sends the hint through review. This is the remaining unnecessary
rewrite in the pairs. Compare it with `synonym-invalid`, where “discard”
changes the meaning. The [meaning experiment](38-meaning.md) tests the new rule.

[Pairs](../app/unseen_cases.py) · [Comparison](../app/unseen.py) · [Tests](../tests/test_wording.py)

---

[Previous ← Who should check a hint the team has never seen?](33-unseen.md) | [Field Guide](README.md) | [Next → Which repair should run first?](35-project-routing.md)
