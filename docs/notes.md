# Architecture notes

Who decides whether a result is ready? In the hint workflow, a critic can
approve a draft that a verifier rejects. Other workflows use different
checks. Follow the decision from the router to the module that records
the result, then look for the evidence that the check actually ran.

[Field Guide](README.md) · [Commands](commands.md) · [Branch guide](branches.md)

## The request path

| Question | Module | Decision |
| --- | --- | --- |
| Which workflow fits? | [Routing](../app/routing.py) | Match the goal, budget and project history to a supported strategy. |
| Who can do the work? | [Registry](../app/registry.py) | Bind each role to a trusted action and enforce ancestry limits. |
| What can run together? | [Delegation](../app/delegation.py) | Reserve calls before starting siblings and preserve report order. |
| Can the result be saved? | [Workspace](../app/workspace.py) | Check the evidence and reject stale revisions. |

## Agents and plans

Each [agent](../app/agent.py) has a stable ID, parent link, action and call
count. A completed call can still produce an unacceptable answer. The
[review loop](../app/orchestrator.py) decides when to stop.

The [planner](../app/planning.py) accepts an offline proposal or a JSON
example. A hint team needs one writer, one critic and one verifier. The
coordinator checks dependencies, depth and the worst-case call budget
before creating the team. Each invocation also checks the shared cap.

## Model access and spending

Run `python -m app.team --provider openai` to use the paid writer and
critic. Each generated round sends two requests. Planning stays local.
Keep credentials in the environment or the ignored `.env.local` file.
The local SQLite ledger in `.originmind/` tracks estimated usage for this
checkout. Review [pricing assumptions](../app/usage.py) and
[request limits](../app/models.py) together before changing models.

## Review and correction

Both providers use the same two-format verifier. Use `python -m app.team --draft "Press J or K to jump."` to review a supplied first draft. Live mode skips the first generation request in this case. The evidence-based critic uses `OpenAIRoles.review`. Retain `critique` only as the baseline comparison. The review records categories, exact quotes, fixes and an alternative. Any repeated draft ends the loop. A local check pass with unresolved criticism remains unaccepted.

`python -m app.evaluate` runs two offline sets. The three-case `--live` evaluation sends up to six paid requests. The sets are public development examples now. Use fresh labels and tasks for future generalization claims.

## Strategy benchmarks

`python -m app.benchmark` compares four strategies on 60 shared offline fixtures with five timing repetitions. `--case extra-step-F` traces one decision. `--json` includes the individual outcomes and feedback. The optional `--live` mode generates one fresh draft and permits at most six requests through one meter. Shared operations count in each strategy's standalone estimates. Only the meter reports the total actually consumed.

The benchmark allows one review and at most one rewrite. The regular team retains its full review loop. The grading policy accepts two listed paraphrases beyond the two product formats. Offline scripted results and one successful live sample do not establish a general winner.

## Specialist teams

`python -m app.delegate` runs the portfolio planner. Each agent may solve or request children. The engine in delegation.py validates the batch, reserves calls for siblings and synthesis, and binds each generated label to one trusted text action. The optional OpenAI provider uses the same request adapter and meter as the hint demos. See `--json` for parent IDs, assignments, available capacity, contributions and totals. The returned brief has no independent correctness check. Each agent has a single text action.

## Parallel execution

Use `python -m app.delegate --workers 2 --delay-ms 100` for a free demonstration.
The CLI defaults to one worker. Parallel branches divide remaining capacity
before launch. Keep registration on the event loop, only agent calls in the
pool, and network waits outside the meter lock. The live adapter was tested
with simulated responses and a temporary ledger.

The [capacity experiment](32-capacity.md) supplies a local demand estimate
to `delegate`. The scheduler reserves complete groups before dividing
leftovers. Normal delegation still uses even shares in parallel. Keep
the fixed workloads as regression checks when changing either policy.

## Project memory

Use `--project NAME` to persist completed trees and the audience decision in
the ignored `.originmind/projects.sqlite3`. One prior revision supplies context
for the whole run. Publication checks the version inside a write transaction.
Use `python -m app.workspace NAME --history` to inspect revisions. Keep stored
content local by default. Live projects require explicit `--share-memory`.
The adapter tests simulate network calls.

## Interface verification

`python -m app.integrate` runs a local verifier and scoped specialist edits on
JSON proposals. Named interface projects use workspace storage and retain prior
rules unless explicitly changed. Keep them separate from free-text briefs.
Missing authority on disputed fields blocks publication. Recheck the actual
contributions at the storage boundary. Tests cover ambiguous decisions,
incorrect edits and failed publication.

## Runtime checks

`python -m app.integrate --execute` adds six runtime checks after contract
verification. The trusted demo uses loopback HTTP and in-memory SQLite.
Only approved JSON settings can change. Execution-enabled revisions keep
their tests on subsequent runs. Workspace publication repeats the suite
before obtaining the write lock. Keep the runtime and contract budgets
separate. Run `python -m unittest -v tests.test_execution` for failure cases.

## Python code repair

`python -m app.integrate --repair-code offline` stages a scripted proposal.
The optional OpenAI provider gets the extractor task, candidate source and
failed checks. Keep the full canonical source allowlist in code_repair.py.
Python isolated mode alone cannot contain arbitrary code. Revalidate saved
source before each execution. Published projects automatically replay the
accepted function without a paid request. Tests use simulated model replies.

## Strategy selection

`python -m app.route` selects an offline workflow. Keep preview mode read-only
and preserve stronger project checks. Regenerate the hint profile with
`python -m app.routing_eval --refresh` after intentional changes to the
training examples or review policy. Run the parity tests against the four benchmark strategies.

Keep the [paired review comparison](31-review.md) separate from router fitting.
Its 24 probes use new keys and actions. The four original strategies remain
the reference for routing.

## Open questions

Evaluate routing on fresh task patterns and consider a progress timeline.
