# What has to happen first?

The [router](12-routing.md) can choose a workflow for one task. A planner
has a different job. It identifies the pieces of a request and asks which
ones need a result from another step.

## Read the same brief two ways

    python -m app.plan "Plan introduction and contact alongside verify API contract then test API"

The offline parser understands the local demo names and two connectors.
`alongside` puts tasks in the same group. `then` makes the next group wait
for every task in the previous group. This example produces the following plan.

| Stage | ID | Assignment | Prerequisites | Local strategy |
| --- | --- | --- | --- | --- |
| 1 | t1 | Plan introduction and contact | None | Parallel specialists |
| 1 | t2 | Verify API contract | None | Contract review |
| 2 | t3 | Test API | t1 and t2 | HTTP and SQLite checks |

That last dependency is worth questioning. The API test needs a contract,
but why should it wait for portfolio copy? The offline parser follows the
grouping literally. A model can express a narrower dependency.

## Give the model a natural-language brief

This optional command sends the request to OpenAI and may incur a charge.
Use your own authorized [local credential](03-models.md). Avoid sensitive
information. The planner makes one request per invocation, including previews.

    python -m app.plan --provider openai --max-steps 3 "For the OriginMind demos, check the API contract before testing the API. Separately plan an introduction and contact section for the portfolio."

The [planner](../app/task_plan.py) asks for a structured reply. In a live
preview of the command above, the model chose three roles. Python grouped
the tasks by their prerequisites.

| Stage | ID | Role | Depends on | Local strategy |
| --- | --- | --- | --- | --- |
| 1 | A | API reviewer | Nothing | Contract review |
| 1 | C | Portfolio planner | Nothing | Parallel specialists |
| 2 | B | API tester | A only | HTTP and SQLite checks |

The tester could start as soon as the contract review finished. The
portfolio work was independent. Here is the tester's assignment before
the router added its strategy.

```json
{
  "id": "B",
  "role": "API tester",
  "task": "Test the OriginMind demo API",
  "check": "API test is performed after contract review",
  "action": "Test API",
  "depends_on": ["A"]
}
```

The preview returned `review required` because the model recorded explicit
constraints. No workflow ran. This one successful request used 312 input
tokens and 242 output tokens at an estimated $0.0001522. Future plans and
costs may vary. Notice that the proposed check describes ordering. Only
running the service tests can establish whether the API works.

The response also carries an objective, constraints and a clarification
question. If essential information is missing, the model should return
one question and no tasks. A real-world request such as launching a website
can have manual assignments. The built-in portfolio exercise only produces
a text brief.

## What Python checks

1. The schema limits the shape of the response. Local validation checks
   every field, rejects duplicate IDs and unknown actions, and enforces
   `--max-steps` (four by default, one to six). This counts plan entries,
   not the calls inside each workflow.
2. Python checks that all prerequisite IDs exist. A topological sort groups
   ready tasks into stages even if the model lists them backwards. Circular
   dependencies stop the whole plan before any action starts.
3. The router selects a strategy for each supported action. Roles, task
   descriptions and success checks are text. They grant no tool access.
   The model cannot choose credentials, project files or arbitrary commands.
4. A manual step or explicit constraint marks the entire plan for review.
   Python cannot guarantee that the model extracted every requirement or
   that the proposed checks cover the user's intent. Compare the preview
   with the original request.

## Run the local example

    python -m app.plan "Verify API contract then test API" --run

The [runner](../app/plan.py) executes the validated demo actions in order.
By default it stops on the first unsuccessful action. Independent tasks are eligible
to run together, but the runner currently executes them sequentially.
`--workers` controls parallel work inside each workflow. Dependencies govern
ordering only. Each demo uses its own default inputs and built-in checks.
The text in `check` is a review aid, not an executable test.

Use `--static-only` to block local HTTP tests and code trials. This flag
does not disable an explicitly requested OpenAI planning call. Use `--json`
to inspect routes and results. Combining `--run` with OpenAI generates a
fresh proposal and can run its supported demo actions immediately.

Exit 0 indicates a valid preview or successful run. Exit 1 covers a
clarification, a blocked review or an unresolved workflow. Exit 2 indicates
invalid inputs or an invalid graph. Exit 3 indicates a provider or local
infrastructure error. A provider failure never silently selects the offline
planner. [Automated tests](../tests/test_task_plan.py) use simulated model
responses and exercise the local workflows.

---

[Field Guide](README.md) | [Next → When plans meet reality](14-recovery.md)
