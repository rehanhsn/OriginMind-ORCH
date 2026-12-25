# Project notes

Repository: https://github.com/rehanhsn/OriginMind-ORCH

Phase 1 was merged into main from feature/core-agent in [pull request #1](https://github.com/rehanhsn/OriginMind-ORCH/pull/1).

Phase 2 branch: feature/phase-2-planning, based on feature/core-agent. See [the Phase 2 guide](02-planning.md).

Phase 3 branch: feature/phase-3-llm, based on feature/phase-2-planning. See [the live integration guide](03-models.md).

Phase 4 branch: feature/phase-4-critic, based on feature/phase-3-llm. See [the critic guide](04-review.md).

Phase 5 branch: feature/phase-5-benchmark, based on feature/phase-4-critic. See [the benchmark guide](05-benchmarks.md).

Phase 6 branch: feature/phase-6-delegation, based on feature/phase-5-benchmark. See [the delegation guide](06-teams.md).

Phase 7 branch: feature/phase-7-parallel, based on feature/phase-6-delegation. See [the parallel execution guide](07-parallel.md).

Phase 8 branch: feature/phase-8-workspace, based on feature/phase-7-parallel. See [the workspace guide](08-memory.md).

Phase 9 branch: feature/phase-9-verification, based on feature/phase-8-workspace. See [the integration guide](09-verification.md).

Phase 10 branch: feature/phase-10-execution, based on feature/phase-9-verification. See [the execution guide](10-execution.md).

Phase 11 branch: feature/phase-11-code-repair, based on feature/phase-10-execution. See [the repair guide](11-repair.md).

Phase 12 branch: feature/phase-12-routing, updated to the organized main layout. See [the routing guide](12-routing.md).

## Working agreement

Rehan is learning engineering by building a multi-agent platform. Keep working code, tests and explanations together in this private repository. Proceed with routine engineering decisions without quizzes or repeated confirmations. Summarize decisions and unresolved limits. Keep secrets out of Git. Check the current branch and remote before editing. The original Windows workspace and GitHub were committed independently via the connector. Compare files or use a fresh clone instead of force-pushing.

## Product direction

A coordinator should eventually choose strategy, model and roles for each goal. Workers can request bounded child specialists. Critics challenge approaches before expensive work and review results against user requirements with concrete evidence and proposed fixes. Independent checks can veto approval. Preserve a history, cap retries, detect stalls and report uncertainty. The long-term goal is verified user outcomes under time, cost and permission limits.

## Completed offline baseline

Python 3.10+ standard library. Run python -m unittest -v, python -m app.demo and python -m app.team --key Space --action "move left" --max-chars 16. The original worker/critic loop and tests remain. The reusable Agent has a UUID, parent link, role, callable, count and lifecycle. Registry validates ancestry and limits. AgentFactory creates registered roles on demand. Task carries constraints. The coordinator validates a proposed plan before creating the execution team. Both the original demo and the planned team share orchestrator.run_rounds. The critic belongs to the writer while the verifier reports to the coordinator. A completed call can still return an unresolved result.

In Phase 2, planning.py accepts a proposal from an offline callable or a JSON example via team.py. A round requires one Writer, one Critic and one Verifier. Validation enforces the role list, dependency order, depth, revision ceiling and worst-case call budget. Each invocation also checks the shared cap.

## Phase 3 live mode

`team.py --provider openai` uses the OpenAI Responses API. Two independent GPT-6 Luna requests per generated round produce a hint and structured findings. Planning remains scripted. The code is synchronous and has no autonomous decomposition, arbitrary tools or frontend.

Keep tests offline. The ignored `.env.local` and `.originmind/` directory must stay out of Git. The SQLite ledger counts estimated usage for this checkout. Review current pricing in usage.py and the request limits in models.py together before changing models.

## Phase 4 review and correction

Both providers now use the same two-format verifier. Use `team.py --draft "Press J or K to jump."` to review a supplied first draft. Live mode skips the first generation request in this case. The new critic uses `OpenAIRoles.review`. Retain `critique` only as the Phase 3 comparison. The review records categories, exact quotes, fixes and an alternative. Any repeated draft ends the loop. A local check pass with unresolved criticism remains unaccepted.

`python -m app.evaluate` runs two offline sets. The three-case `--live` evaluation sends up to six paid requests. The sets are public development examples now. Use fresh labels and tasks for future generalization claims.

## Phase 5 benchmark

`python -m app.benchmark` compares four strategies on 60 shared offline fixtures with five timing repetitions. `--case extra-step-F` traces one decision. `--json` includes the individual outcomes and feedback. The optional `--live` mode generates one fresh draft and permits at most six requests through one meter. Shared operations count in each strategy's standalone estimates. Only the meter reports the total actually consumed.

The benchmark allows one review and at most one rewrite. The regular team retains its Phase 4 loop. The grading policy accepts two listed paraphrases beyond the two product formats. Offline scripted results and one successful live sample do not establish a general winner.

## Phase 6 delegation

`python -m app.delegate` runs a synchronous portfolio demonstration. Each agent may solve or request children. The engine in delegation.py validates the batch, reserves calls for siblings and synthesis, and binds each generated label to one trusted text action. The optional OpenAI provider uses the same request adapter and meter as the hint demos. See `--json` for parent IDs, assignments, available capacity, contributions and totals. The returned brief has no independent correctness check. No arbitrary tools or persistent agent state.

## Phase 7 parallel execution

Use `python -m app.delegate --workers 2 --delay-ms 100` for a free demonstration.
The CLI defaults to one worker. Parallel branches divide remaining capacity
before launch. Keep registration on the event loop, only agent calls in the
pool, and network waits outside the meter lock. The live adapter was tested
with simulated responses and a temporary ledger.

## Phase 8 project memory

Use `--project NAME` to persist completed trees and the audience decision in
the ignored `.originmind/projects.sqlite3`. One prior revision supplies context
for the whole run. Publication checks the version inside a write transaction.
Use `python -m app.workspace NAME --history` to inspect revisions. Keep stored
content local by default. Live projects require explicit `--share-memory`.
The adapter tests simulate network calls.

## Phase 9 interface verification

`python -m app.integrate` runs a local verifier and scoped specialist edits on
JSON proposals. Named interface projects use Phase 8 storage and retain prior
rules unless explicitly changed. Keep them separate from free-text briefs.
Missing authority on disputed fields blocks publication. Recheck the actual
contributions at the storage boundary. Tests cover ambiguous decisions,
incorrect edits and failed publication.

## Phase 10 executable integration

`python -m app.integrate --execute` adds six runtime checks after contract
verification. The trusted demo uses loopback HTTP and in-memory SQLite.
Only approved JSON settings can change. Execution-enabled revisions keep
their tests on subsequent runs. Workspace publication repeats the suite
before obtaining the write lock. Keep the runtime and contract budgets
separate. Run `python -m unittest -v tests.test_execution` for failure cases.

## Phase 11 Python code repair

`python -m app.integrate --repair-code offline` stages a scripted proposal.
The optional OpenAI provider gets the extractor task, candidate source and
failed checks. Keep the full canonical source allowlist in code_repair.py.
Python isolated mode alone cannot contain arbitrary code. Revalidate saved
source before each execution. Published projects automatically replay the
accepted function without a paid request. Tests use simulated model replies.

## Phase 12 routing

`python -m app.route` selects an offline workflow. Keep preview mode read-only
and preserve stronger project checks. Regenerate the hint profile with
`python -m app.routing_eval --refresh` after intentional changes to the
training examples or review policy. Run the parity tests against Phase 5.

## Next milestones

1. Compare a verification-only path with independent review on new tasks to isolate the value of the critic.
2. Evaluate the impact of unused branch capacity and compare matched workloads. Preserve the fixed benchmarks as regression checks.
3. Evaluate routing on fresh task patterns and consider a progress timeline.
