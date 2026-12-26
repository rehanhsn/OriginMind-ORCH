# What worked last time?

A checkpoint answers “What have we already finished in this plan?”
A learning profile answers “Which fix has worked for this failure before?”
Use a checkpoint to resume one run and a profile to compare different runs.

## Watch a decision change

Run this command three times with a fresh profile name. Leave out
`--checkpoint` so each run performs the work again.

    python -m app.plan "Test API" --run --replan offline --learn practice

| Run | Earlier repairs that passed | What happens now |
| --- | --- | --- |
| First | 0/0 | The offline planner picks repair. All checks run. |
| Second | 1/1 | One example is too little to change the decision. |
| Third | 2/2 | The runner selects repair directly and verifies it again. |

The API demo starts with the same faults on every fresh run. These
successes show that a fix is repeatable on this example. They do not
measure how often it would work on an unfamiliar project.

Add `--json` to inspect `recovery.decisions[0].learning`. The counts show
what was known **before** the decision. The new outcome enters the next
run's history only after the recovery attempt returns.

## Give one repair slot to the right task

Imagine the API repair failed twice and a parallel portfolio task also
failed. Only one recovery remains. Here is the simulated case from the
[tests](../tests/test_lessons.py).

| Eligible action | Passed | Rank |
| --- | --- | --- |
| Repair the API | 0/2 | −1 |
| Retry the portfolio with one worker | 0/0 | 0 |

The portfolio goes first. The API stays failed and its dependents wait.
With no alternative, the planner can still try the low-ranked action.
History changes priority without permanently ruling out a fix.

The [scoring rule](../app/lessons.py) uses the latest five attempts per
match. Fewer than two attempts score zero. Otherwise the rank is
`(passes − failures) / attempts`. Equal ranks keep plan order. This is a
simple scheduling rule, not a probability of success.

The [runner](../app/recovery.py) reuses a choice only if at least two
attempts match and every retained attempt passed. A new failure removes
that shortcut until it leaves the window. A reused choice still spends
one recovery slot, runs the workflow and must pass. Setting
`--max-replans 0` prevents all recovery attempts.

## What the team remembers

- Learning is optional. Without `--learn` the runner ignores these records.
  Choose a short profile name using letters, digits, underscores or hyphens.
- A match uses the normalized demo action, workflow, worker count, exit
  code, failed check names and proposed strategy. Step IDs can change.
  Use a fresh profile after changing the demo implementation.
- The local `lessons` table in `.originmind/recovery.sqlite3` stores the
  profile name, a fingerprint and pass or fail in insertion order.
  Keep names free of secrets. Separate checkpoint records can include
  full briefs and outputs. Reopening completed work adds no observation.
- With `--replan openai`, a trusted choice skips the paid recovery call.
  Other decisions still use the selected planner. History stays local.
  Initial planning is separate. No model weights change.

---

[Previous ← When plans meet reality](14-recovery.md) | [Field Guide](README.md) | [Next → Does the lesson travel?](16-transfer.md)
