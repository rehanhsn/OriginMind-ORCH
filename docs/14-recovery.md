# When plans meet reality

A portfolio introduction is ready. Three checks on the API fail. Should
the team write the introduction again? Can the extractor start yet?

## Pause at the failure

Use a fresh checkpoint name. This first run deliberately leaves the API
unrepaired and exits with code 1.

    python -m app.plan "Plan introduction alongside Test API then Repair client extractor" --run --replan offline --max-replans 0 --checkpoint lesson

| Task | At the checkpoint | When recovery succeeds |
| --- | --- | --- |
| t1 · Plan introduction | Passed independently | Reuse the saved result |
| t2 · Test API | ID order, response field and client checks failed | Apply local fixes and rerun the checks |
| t3 · Repair client extractor | Waiting for prerequisites | Run once they pass |

## Resume with one decision

    python -m app.plan "Plan introduction alongside Test API then Repair client extractor" --run --replan offline --max-replans 1 --checkpoint lesson

Look for `Reused: t1`. The history still shows the first failure. Add
`--json` and inspect `recovery.decisions[0].evidence` and `revised` to
compare the observations with the new schedule. Reopening a completed
checkpoint shows its history without executing the tasks again.

The [runner](../app/plan.py) normally stops at the first failure. With
replanning enabled, the [recovery loop](../app/recovery.py) finishes any
other ready work first. It changes how a failed task runs and preserves
the original dependencies. Only a passing result releases dependent work.
The demos use separate inputs. A dependency transfers completion status,
not files or generated code.

## Who decides?

Python offers a scoped repair for failed API checks, a one-worker run for
a failed parallel workflow, or a retry for an infrastructure error. Each
option can be tried once per task. The offline planner takes the available
action. A live planner can also stop. If no action remains, the run stops
without asking a model. The limit is one decision by default and at most
three across the checkpoint. A saved stop ends recovery for that checkpoint.

To try a paid decision, substitute `--replan openai` in the **second**
command before resuming. Use your own locally configured key. The recovery
request contains task IDs, workflow type, failed check names, available
choices and remaining budget. It excludes the original brief and raw
outputs. Python checks the choice and reason and rejects extra fields.
The model cannot supply commands, waive tests or invent new tasks.

In one live run the model selected repair. The request used 175 input
and 43 output tokens, estimated at $0.000039. Actual usage can vary.
Initial planning is separate. Named checkpoints require the default
offline initial planner so the same plan can be reproduced.

## What stays on disk?

The ignored local file `.originmind/recovery.sqlite3` holds the plan,
results and history in plain text. Keep secrets out of briefs. Reuse the
same name and plan to resume after a provider error. Use a new name after
changing the plan or underlying demo code, or omit `--checkpoint` for a
fresh run. [Recovery tests](../tests/test_recovery.py) cover failed repairs,
invalid proposals and conflicts between writers.

---

[Previous ← What has to happen first?](13-plans.md) | [Field Guide](README.md) | [Next → What worked last time?](15-lessons.md)
