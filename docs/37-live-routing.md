# When is a model worth asking for a second opinion?

“Tap F1 twice to show or hide map.” names the right key and action.
The extra press changes the instruction. Which reviewer would you choose
before you know who will catch it?

## What can I try for free?

    python -m app live-routing --case map-repeat
    python -m app live-routing --case map-once --json

The first command compares four scripted strategies and the local router.
The second changes the draft to a valid instruction. Both use held-out
examples. Neither loads a key or invents a model decision.

| Choice | What it does | Offline result on `map-repeat` |
| --- | --- | --- |
| A · Worker | Keep the supplied draft | Leaves “twice” in place |
| B · Self-review | Ask the author to check it | Misses the extra press |
| C · Critic | Ask an independent reviewer | Misses the extra press |
| D · Critic + checks | Add an exact format check and recheck a rewrite | Delivers “Press F1 to show or hide map.” |
| Local router | Choose using the training profile and wording rules | Picks D |

For `map-once`, the local router recognizes a valid one-key instruction
and picks A. Keeping a good draft matters as much as fixing a bad one.

## What changes with a live model?

This opt-in command uses your OpenAI account and can incur charges.

    python -m app --metrics live-routing --case map-repeat --live

1. The local router uses a profile fitted on 36 training examples. It
   sees only the task and the draft from the evaluation case.
2. A separate model request receives the goal, draft and descriptions of
   A through D. It returns one letter and a short reason. It cannot see
   the local decision, the case name, the answer label or the reviews.
3. With both choices fixed, the benchmark runs all four strategies on
   the same starting text. The model supplies the two reviews and any
   rewrites. Python still checks the exact format for D.
4. The [grader](../app/benchmark_cases.py) scores the original using its
   stored label. For a changed answer, it checks a small list of accepted
   forms and the length limit. This can reject a valid paraphrase outside
   that list. A blocked delivery is recorded as `withheld`.
5. Each router gets the result of the strategy it chose. Neither gets
   a second try after seeing the scores.

The same model plays several roles in separate requests. This tests
how role instructions and a local verifier affect one draft. A single
comparison cannot tell you which router usually wins.

## What happened when both routers saw “twice”?

In one live v0.4.0 `map-repeat` run with `gpt-6-luna`, both routes removed
the extra press. Only one answer matched the grading rules.

| Router | Pick | Answer | Grade | Requests | Estimated USD |
| --- | --- | --- | --- | ---: | ---: |
| Local | D · Critic + checks | `Press F1 to show or hide map.` | Correct | 2 | 0.0001792 |
| Model | B · Self-review | `F1: Show or hide map.` | Wrong | 3 | 0.0002201 |

Compare the model's answer with the accepted form `F1: show or hide map`.
The capital S and final period changed the score even though the key and
action were right. When you read a failure, check whether the user would
take the wrong action or whether the answer missed a formatting rule.

The [new meaning check](38-meaning.md) accepts that recorded answer in
an offline replay. The table preserves the original run and its grades.

The independent critic alone (C) produced the same answer as D for
$0.0001777, the lowest estimated cost among correct strategies. The
model's routing decision itself cost an estimated $0.0000969, included
in its row. The full comparison shared six requests across the strategies
and used 1,140 input and 624 output tokens in 15.9 seconds. Its estimated
total was $0.000426. Repeating the experiment may give different results.

## How much work did each choice need?

Use `--json` to inspect the rows. Each fixed strategy shows its own
request count, input and output tokens, estimated dollars and time.
The starting draft is supplied, so A requires no model call. Choosing A
through the model still costs one routing request.

| Field | Question it answers |
| --- | --- |
| `routes.local`, `routes.model` | What did each router select and deliver? The model row appears only in live mode. |
| `decision` | How much did choosing the strategy cost? |
| `usage` | How much did choosing and running that route cost together? |
| `cheapest_correct` | Which fixed strategies tied for the lowest estimated API cost among correct deliveries? |
| `extra_usd` | How much more did a correct route cost than the cheapest correct fixed strategy? A wrong or withheld answer gets no savings credit. |
| `actual_usage` | What did the shared experiment consume after fitting the profile? |

The comparison shares a critic between C and D and reuses identical
rewrite requests. The maximum is six requests for one example, including
one routing decision, two reviews and up to three rewrites. Adding the
rows would count shared work repeatedly. Use [run metrics](36-run-metrics.md)
for whole-command time and outstanding reservations.

If a request fails or returns an invalid decision, the command exits
with status 3 and reports available usage on standard error. It prints
no partial ranking and makes no automatic retry.

[Experiment](../app/live_routing.py) · [Shared strategies](../app/benchmark.py) · [Simulated API tests](../tests/test_live_routing.py)

---

[Previous ← What did this run cost?](36-run-metrics.md) | [Field Guide](README.md) | [Next → Did the instruction change?](38-meaning.md)
