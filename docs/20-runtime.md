# When reality disagrees

Suppose three tasks fail and two retries remain. The first repair has
passed three times before. You try it again and it fails. Should the
second choice still rely on the same evidence?

## Read a running plan

    python -m app.plan "Test API" --run --replan offline --learn studio --monitor

Use a fresh profile and repeat the command four times. On the first
run the repair has no prediction. After two exact successes the runner
expects a pass. After three it can select the repair locally. Each time
it executes the checks and records what actually happened.

The [monitor](../app/runtime.py) works at attempt boundaries. It samples
the [environment](19-environment.md) at startup and after each initial
attempt or recovery. It records elapsed time, the expected outcome, the
observed result and any change in tracked conditions. An initial attempt
has no recovery prediction. Timing is diagnostic only.

| Observation | What happens next |
| --- | --- |
| A dependency file changed | Look up the new environment before the next decision. Skip learning from a retry that crossed the change. |
| A favored retry failed | Compare exit codes and failed checks to see whether the symptom persisted or changed. Reconsider matching decisions. |
| A low-ranked retry passed | Record the unexpected success and reconsider matching decisions too. |
| The planner had no prediction | Keep the verified outcome without claiming a surprise. |

After a surprise in a stable environment, the [runner](../app/recovery.py)
sets matching priorities to neutral and asks the planner for the next
eligible choice. A match requires the same domain, workflow, recovery
action, original exit code and failed checks. Unrelated work keeps its
own evidence. The override lasts through the rest of the plan in that
environment, including a checkpoint resume. A new run uses the updated
history. A change of environment ends the override.

Passed tasks remain complete. A failed prerequisite still blocks
dependent tasks. A new observation never grants another retry, repeats
a spent strategy or makes an unchecked result pass. A monitored checkpoint
follows the last sampled environment. Reopen it with the same profile,
mode and final conditions.

## Watch two surprises unfold

    python -m app.learning_eval
    python -m app.learning_eval --json

The [benchmark](../app/learning_eval.py) uses temporary databases and
scripted outages. Successful attempts execute the offline portfolio
workflows. Each strategy sees the same task orders, outages and limits.
Training runs are separate. No dependency is installed or external API
called.

**A release changes during execution.** Both versions have their own
training history. The first task changes a temporary requirements file
before it returns. In JSON, find a `runtime` row under
`runtime["mid-run switch"].rows`. The first sample shows a dependency
change. Compare `retried` with the startup-only `environment` row for the
same action order. Monitoring recovered 4/4 retries here. Startup-only
tracking recovered 0/4.

**A trusted retry fails with no visible change.** In
`runtime["unexpected retry"].rows`, inspect the last two samples and
`history[1].candidates`. The first retry contradicts a prediction.
The next decision shows the prior and revised trust verdicts. With a
shared reversal, monitoring recovered 1/4 retries against startup-only
tracking's 0/4. With an isolated failure it recovered 1/4 against 2/4.
These two effects canceled out.

## Compare the full run

| Strategy | Original retries | Mid-run switch | Unexpected retry | All retries | Tasks passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| No learning | 7/12 | 2/4 | 2/8 | 25/52 | 27/100 |
| Exact match | 8/12 | 2/4 | 2/8 | 26/52 | 28/100 |
| Transfer | 9/12 | 2/4 | 2/8 | 27/52 | 29/100 |
| Confidence | 8/12 | 2/4 | 2/8 | 26/52 | 28/100 |
| Environment | 8/12 | 0/4 | 2/8 | 26/52 | 28/100 |
| Runtime | 8/12 | 4/4 | 2/8 | 30/52 | 32/100 |

The totals include the [earlier challenges](19-environment.md). Each
strategy runs 48 plans. Only two can finish because all other plans
include a persistent outage. Check the JSON `overall` section for the
combined timing and local planner calls. Extra file reads take time.

Monitoring cannot interrupt a stuck task, see a change that disappears
between samples or predict a silent outage before observing a result.
Its advantage in this controlled exercise came from visible switches.
Different workloads may favor a cheaper strategy.

[Runtime tests](../tests/test_runtime.py) · [Benchmark tests](../tests/test_learning_eval.py)

---

[Previous ← What changed?](19-environment.md) | [Field Guide](README.md) | [Next → A checkout of its own](21-projects.md)
