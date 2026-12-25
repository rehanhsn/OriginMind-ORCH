# Project First | Codex handoff

Repository: https://github.com/rehanhsn/first-orchestrator
Phase 1 branch: feature/core-agent. Review: https://github.com/rehanhsn/first-orchestrator/pull/1.

## Working agreement

Rehan is learning engineering by building a multi-agent platform. Keep working code, tests and explanations together in this private repository. Proceed with routine engineering decisions without quizzes or repeated confirmations. Summarize decisions and unresolved limits. Keep secrets out of Git. Check the current branch and remote before editing. The original Windows workspace and GitHub were committed independently via the connector. Compare files or use a fresh clone instead of force-pushing.

## Product direction

A coordinator should eventually choose strategy, model and roles for each goal. Workers can request bounded child specialists. Critics challenge approaches before expensive work and review results against user requirements with concrete evidence and proposed fixes. Independent checks can veto approval. Preserve a history, cap retries, detect stalls and report uncertainty. The long-term goal is verified user outcomes under time, cost and permission limits.

## Completed offline baseline

Python 3.10+ standard library. Run python -m unittest -v, python demo.py and python team.py --key Space --action "move left" --max-chars 16. The original worker/critic loop and tests remain. The reusable Agent has a UUID, parent link, role, callable, count and lifecycle. Registry validates ancestry and limits. AgentFactory creates registered roles on demand. Task carries constraints. The coordinator invokes a scripted planner, builds the team, and delegates revisions to orchestrator.run. The critic belongs to the writer while the verifier reports to the coordinator. A completed call can still return an unresolved result.

This prototype is synchronous and in memory. The planner returns a fixed role list. There is no model integration, autonomous decomposition, paid usage, arbitrary tool execution or frontend.

## Next milestones

1. Define validated planner output with dependencies and budgets. Reject cycles, unknown roles and excessive depth before starting work. Keep a deterministic fake provider for tests.
2. Add a provider interface, isolated worker and critic inputs, structured findings and usage tracking. Keep offline mode as the default.
3. Compare single worker, self-review, independent review and review plus tests on the same tasks. Measure accuracy, false approvals, unnecessary revisions, cost and latency.
4. Add bounded parallel scheduling, shared project artifacts, verification of integrated results and persistence. Then expose progress via FastAPI and a React timeline. Defer infrastructure until justified.
