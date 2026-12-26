# When should we trust experience?

A repair worked twice. Should the agent try it first? Should it skip
asking the planner? Those decisions have different consequences.
The confidence policy lets the agent favor a repair before it can
reuse the choice on its own.

## Watch one repair earn trust

Run this command four times with a fresh profile name. Each run starts
the local API example again. Leave out `--checkpoint` for this exercise.

    python -m app.plan "Test API" --run --replan offline --learn practice --confidence

| Run | Previous exact results | Verdict | Who chooses? |
| --- | --- | --- | --- |
| 1 | None | Neutral | Planner |
| 2 | One pass | Neutral | Planner |
| 3 | Two passes | Prefer | Planner, with higher priority for this repair |
| 4 | Three passes | Reuse | Runner, with a fresh verification |

With only one eligible repair, changing priority has no visible effect
on order. Look for the **Trust** line to see the reason. Reuse still
spends one recovery decision. A failed check keeps dependent work blocked.

## Follow the evidence

The [policy](../app/lessons.py) looks at up to five recent outcomes. These
thresholds are engineering choices. They don't estimate a probability.

- **Neutral** gives the candidate rank zero. This happens when evidence
  is missing, insufficient or mixed. Tied candidates keep plan order.
  The selected planner gets the current failure evidence without history.
- **Prefer** raises priority after two consistent exact passes. Related
  portfolio results require at least three consistent passes and at least
  two thirds topic overlap. Related results can only influence order.
- **Defer** lowers priority for consistent failures at the same thresholds.
  The planner can still try that action if no better option remains.
- **Reuse** requires at least three exact passes and no failures in the
  window. Only this verdict can skip a planner call.

Any exact observation takes precedence over related evidence. If the
fourth repair fails, the next run sees three passes and one failure.
It returns to neutral until the disagreement leaves the window. The
runner learns from verified attempts, so an untried task may retain
stale history. Use a new profile after changing the underlying workflow.

Use `--confidence` with `--learn`. It includes topic matching. Choose
`--transfer` instead to use the original transfer scoring rules.

## Compare all four policies

This comparison covers the first four policies. The command also runs
the [environment-aware policy](19-environment.md).

    python -m app.learning_eval
    python -m app.learning_eval --json

The [original comparison](17-learning.md) gives each policy the same
12 plans. Initial outages and persistent failures are simulated. When
an outage clears, real local portfolio agents execute the workflow.

| Policy | Retry successes | Unfamiliar pairs | Tasks passed | Plans complete | Local planner calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| No learning | 7/12 | 4/8 | 9/24 | 2/12 | 12 |
| Exact matches | 8/12 | 4/8 | 10/24 | 2/12 | 10 |
| Transfer | 9/12 | 5/8 | 11/24 | 2/12 | 10 |
| Confidence | 8/12 | 4/8 | 10/24 | 2/12 | 12 |

Confidence held back after only two related observations. This saved
one retry on reversed outcomes and cost two on favorable pairs compared
with transfer. Ten plans contain an outage that never clears, so no
policy can complete more than two. All model costs and token counts
are zero in this offline exercise. The command measures local time.

## Change one observation

The [benchmark](../app/learning_eval.py) also runs two separate challenges.
One history has three passes for the first brief and three failures for
the second. The other flips the last observation for both. Each challenge
tests exact and related tasks, both outage directions and both task orders.
Each run gets an isolated copy of its starting history.

| Related pair | Transfer | Confidence |
| --- | ---: | ---: |
| Consistent history, usual outage | 2/2 | 2/2 |
| Consistent history, reversed outage | 0/2 | 0/2 |
| Mixed history, usual outage | 2/2 | 1/2 |
| Mixed history, reversed outage | 0/2 | 1/2 |

All four policies score 4/8 in each balanced challenge. Strong historical
evidence can still be wrong when conditions change silently. With mixed
evidence the confidence policy splits its choices across the two orders.
This limits losses on reversals while giving up some successful retries.

For a concrete decision, inspect `challenges.contradictory.rows` in JSON,
choose a row with mode `confidence`, then read `history[0].candidates`.
Each candidate has a rank, a trust verdict and a reason.

[Policy tests](../tests/test_confidence.py) · [Benchmark tests](../tests/test_learning_eval.py)

---

[Previous ← Does learning actually help?](17-learning.md) | [Field Guide](README.md) | [Next → What changed?](19-environment.md)
