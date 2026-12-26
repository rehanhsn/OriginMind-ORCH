# Does learning actually help?

Two tasks fail. Only one can recover, and the team has one retry.
Can previous results help it choose the right task?

    python -m app.learning_eval

The [benchmark](../app/learning_eval.py) includes six policies.
This chapter covers the original three. See [When should we trust experience?](18-confidence.md)
for confidence rules and [What changed?](19-environment.md) for environment tracking.
See [When reality disagrees](20-runtime.md) for runtime monitoring.

The original comparison runs three policies using
the same [recovery loop](../app/recovery.py). In this exercise, transfer
won one more retry than exact matching. All three finished the same
number of plans.

| Policy | How it chooses | Retries passed | Tasks passed | Plans completed | Local planner calls |
| --- | --- | ---: | ---: | ---: | ---: |
| None | Pick the first eligible task | 7/12 | 9/24 | 2/12 | 12 |
| Exact | Prefer a repair that worked on this task | 8/12 | 10/24 | 2/12 | 10 |
| Transfer | Also consider related topics when direct history is missing | 9/12 | 11/24 | 2/12 | 10 |

## Give the teams the same evidence

1. Simulate two outages on **introduction and contact**. Both retries
   run through the real offline portfolio team and pass. On **project
   cards and keyboard navigation**, simulate two persistent outages.
   Both retries fail. These four observations stay outside the scores.
2. Give each learning run a fresh copy of that history. The baseline
   ignores it. Temporary databases keep your personal history separate.
   A scored run cannot teach a later case.
3. Run five contested pairs twice, reversing the task order each time.
   The persistent outage follows its task. The planner sees the same
   initial error for both tasks and cannot see which outage will clear.
4. Add two controls. A healthy pair needs no retries. A pair of
   temporary outages gets two retries. Both plans should finish.

Each mode sees 12 plans and 24 tasks. The ten contested plans always
have one persistent failure, so even a perfect decision leaves them
incomplete. Count successful retries to see whether the team used
its scarce opportunity well. Count completed plans to see what the
user actually received.

## Look at unfamiliar tasks separately

| Contested pair | None | Exact | Transfer |
| --- | ---: | ---: | ---: |
| Familiar tasks from training | 1/2 | 2/2 | 2/2 |
| Related briefs with project cards | 1/2 | 1/2 | 2/2 |
| Related briefs with contact details | 1/2 | 1/2 | 2/2 |
| Same related briefs, outages reversed | 1/2 | 1/2 | 0/2 |
| Too little topic overlap | 1/2 | 1/2 | 1/2 |
| **Unfamiliar pairs only** | **4/8** | **4/8** | **5/8** |

The reversal is the most useful warning. Earlier success on introduction
and contact favors a new brief that adds project cards. When that brief
has the persistent outage, transfer spends the retry on it in both
orders. Exact matching has no history for either new brief and takes
the first task, which works once.

These are deliberately constructed scenarios. The mix of favorable and
reversed outcomes determines the overall score. A one-retry advantage
here gives little evidence about a different mix of real outages.

## Inspect the cost of a decision

    python -m app.learning_eval --json

Compare `summary`, `unfamiliar` and `groups`. In `rows`, check the action
order, `persistent`, `retried` and `history` to reconstruct a decision.
An empty retry denominator has a null rate. The displayed median covers
one recovery run per plan, including local history reads, writes and
workflow execution. Training, copying the database and preparing the
plan are excluded. Modes rotate their start order. Timings vary by machine.

All planner decisions are local. API calls, input and output tokens and
model charges are zero by design. Skipping two local planner calls
doesn't establish savings on a paid model. The [tests](../tests/test_learning_eval.py)
check the matched inputs, isolation, scores and reversal.

---

[Previous ← Does the lesson travel?](16-transfer.md) | [Field Guide](README.md) | [Next → When should we trust experience?](18-confidence.md)
