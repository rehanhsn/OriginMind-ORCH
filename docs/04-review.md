# Show the evidence

A helpful critic can point to the exact words that need attention. Which words are misleading? What should the writer
change? Did the next draft resolve the problem or introduce a new one?

## Trace one correction

From the repository root, run this free offline example.

    python -m app.team --draft "Press J or K to jump."

The goal assigns J to jump. The baseline offline critic checked the ending
of the sentence, so it approved this draft. The evidence-based offline critic flags
the word **or**, asks for one definite instruction and proposes **Press J
to jump.** The verifier separately requires one of the two supported formats.

| Round | Writer | Critic | Verifier |
| --- | --- | --- | --- |
| 1 | Uses your supplied draft | Flags ambiguity | Rejects the format |
| 2 | Returns a single key and action | No findings | Passes |

Try adding `--max-revisions 0`. The critic can suggest a perfect replacement,
but the result remains unresolved. The suggestion has never been reviewed.

## Follow the code

1. [critic.py](../app/critic.py) checks which forms fit the character limit.
   If only the compact form fits, the live writer gets that advice before
   generating text. If neither fits, live mode stops before any paid call.
   This check assumes the two formats of this exercise.
2. [team.py](../app/team.py) routes the same goal and draft to an offline rule set
   or to the live reviewer. Supplying `--draft` uses the writer's first turn
   to return that text. No generation request is needed for that turn.
3. [models.py](../app/models.py) sends the evidence review instructions and a strict JSON
   schema in one request. Python checks the response again before using it.
4. [orchestrator.py](../app/orchestrator.py) returns the findings, suggested
   replacement and verifier failures to the writer. The next review starts
   fresh. One reviewer never sees the other's answers.

Here is an illustrative response for that first draft.

~~~json
{
  "findings": [
    {"category": "ambiguity", "quote": "or K", "fix": "Remove the extra key."}
  ],
  "alternative": "Press J to jump."
}
~~~

Categories cover key, action, contradiction, ambiguity and length. A finding
must quote text that occurs in this draft, including its capitalization.
For an omission, the critic can quote the incomplete instruction. If the
model invents evidence, Python stops the run. Matching a quote proves the
text exists. It cannot prove the critique is justified.

The critic proposes a different hint when requesting changes. The next
writer may use or discard the suggestion. Both reviewers must approve the
result. Neither the critic nor the writer controls the revision budget.

## Read a revision history

The CLI compares sets of issue categories and verifier messages between
rounds. In the example, ambiguity and a format failure disappear. The two
flags can describe the same underlying mistake. A change in counts alone
does not establish improvement.

The loop stops on acceptance, the revision limit or any repeated draft,
including A → B → A. If the latest draft regresses, `best_verified` keeps
the first local pass with the fewest remaining issue types, preferring an
accepted attempt. An earlier local pass with a critic objection is shown
as pending and never turns an unresolved run into success.

## Measure the critic separately

    python -m app.evaluate
    python -m unittest -v

[evaluate.py](../app/evaluate.py) compares the baseline suffix check with the evidence-based offline
rules. Labels describe clear English instructions for one assigned key and
action, within the length limit. Adding an unsupported requirement such as
pressing a key twice counts as an error. A clear paraphrase can earn a
positive label even if it fails the strict output format.

| Offline set | Critic | Correct decisions | Bad hints approved | Good hints rejected |
| --- | --- | ---: | ---: | ---: |
| Regression | Baseline | 9/18 | 8 | 1 |
| Regression | Evidence review | 18/18 | 0 | 0 |
| Separate check | Baseline | 4/8 | 2 | 2 |
| Separate check | Evidence review | 6/8 | 1 | 1 |

The first set informed the review rules. The other eight cases came later.
The evidence-based critic rejected “To dash, press X.” and approved
“Press L twice to lock.” The same verifier blocked every incorrectly approved
hint in both comparisons. The revised offline team also corrected all 11
flawed regression drafts. Its writer knows both permitted templates.
These results describe this small exercise, not general model accuracy.

## What happened in the live test?

This optional command sends the example to OpenAI and can incur charges.

    python -m app.team --provider openai --draft "Press J or K to jump." --max-revisions 1 --max-calls 8

In one run the live critic quoted “or K” and classified the extra key as a
key error. The writer returned “Press J to jump.” Both checks passed.
The first review, revision and second review used three requests, 624 input
tokens and 80 output tokens. The local estimate was $0.0001024.

For an optional paid prompt comparison, `python -m app.evaluate --live` sends
the same three sample cases to each critic version. It uses up to six
requests in one shared budget. The baseline uses `critique`. Evidence review
uses `review`. Only the evaluator sees the labels. This command
does not ask a writer to revise the drafts. The offline table above
contains no live scores.

See [the model guide](03-models.md) for credentials, cost accounting and
failure handling. [test_critic.py](../tests/test_critic.py) uses simulated API
responses to exercise both prompt versions without credentials or charges.

---

[Field Guide](README.md) | [Next → The cost of a second opinion](05-benchmarks.md)
