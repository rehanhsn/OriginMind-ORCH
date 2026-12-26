# Does the lesson travel?

Two portfolio tasks hit an outage. The team has one retry left.
Would it help to know that retrying a smaller brief worked twice?

## Run the comparison

    python -m examples.transfer

The [example](../examples/transfer.py) simulates the initial outages.
The retries use real offline agents. It stores everything in a temporary
database and removes it when the example exits.

First, the team retries **introduction and contact** successfully twice.
Then two profiles face the same pair of failed tasks.

| Task | Fresh profile | Profile with related experience |
| --- | --- | --- |
| t1 · Project cards and keyboard navigation | Goes first on a tie | No shared topics, rank 0 |
| t2 · Introduction, contact and project cards | Waits | Goes first with rank +0.33 |

Both comparisons end with `Plan: stopped`. One retry succeeds in each,
leaving the other failure unresolved. This shows how the team allocates a
limited budget. It doesn't establish that the new order wins more often.

## Follow the decision

1. The [runner](../app/recovery.py) checks which actions are allowed.
   A task with any direct history uses that evidence alone, even if
   the only result is a failure.
2. With transfer enabled, the [matcher](../app/lessons.py) looks for
   portfolio tasks in the same profile with the same workflow, worker
   count, exit code, failure labels and recovery strategy.
3. Count shared topics and divide by the number of distinct topics
   across both briefs. Here, introduction and contact account for two
   out of three topics. This is called Jaccard similarity.
4. Keep the closest distinct topic sets with at least 50% overlap.
   Reordering the same topics doesn't create a new related task.
   Across ties, use the five most recent outcomes in total.
5. One observation leaves the rank at zero. With two or more, multiply
   the usual score by half the similarity. Two passes give
   `(2 − 0) / 2 × ½ × ⅔ = +⅓`. Two failures would give −⅓.

The planner still decides whether to proceed. Related outcomes never
count toward automatic reuse. A retry consumes the usual budget and
must pass its own checks before dependent tasks can run. Its result
then becomes direct experience for the new task.

## Use your own profile

    python -m app.plan "Plan introduction and contact" --run --replan offline --learn studio --transfer
    python -m app.plan "Plan introduction and contact and project cards" --run --replan offline --learn studio --transfer --json

Normal portfolio runs usually succeed immediately. Only actual recovery
attempts create lessons. Use the comparison above to see a failure on
demand. In JSON, look under `recovery.decisions[].learning.candidates`
for a candidate's direct counts, rank and optional `related` summary.

Use `--transfer` on both runs. It indexes fingerprints of the workflow
conditions and supported topics in the local recovery database. An older
exact record can contribute once the same action has been indexed.
Without this flag the runner uses exact matches only. No lesson records
are sent to the planner. The matcher uses the portfolio topic list,
so it cannot infer similarity between arbitrary prose or API tasks.

[Tests](../tests/test_transfer.py) cover changing priorities, conflicting
evidence, replayed checkpoints and unrelated tasks.

---

[Previous ← What worked last time?](15-lessons.md) | [Field Guide](README.md) | [Next → Does learning actually help?](17-learning.md)
