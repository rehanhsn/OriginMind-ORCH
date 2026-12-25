# Project First | Codex handoff

Repository: https://github.com/rehanhsn/OriginMind-ORCH

Phase 1 was merged into main from feature/core-agent in [pull request #1](https://github.com/rehanhsn/OriginMind-ORCH/pull/1).

Phase 2 branch: feature/phase-2-planning, based on feature/core-agent. See [the Phase 2 guide](PHASE_2.md).

Phase 3 branch: feature/phase-3-llm, based on feature/phase-2-planning. See [the live integration guide](PHASE_3.md).

Phase 4 branch: feature/phase-4-critic, based on feature/phase-3-llm. See [the critic guide](PHASE_4.md).

## Working agreement

Rehan is learning engineering by building a multi-agent platform. Keep working code, tests and explanations together in this private repository. Proceed with routine engineering decisions without quizzes or repeated confirmations. Summarize decisions and unresolved limits. Keep secrets out of Git. Check the current branch and remote before editing. The original Windows workspace and GitHub were committed independently via the connector. Compare files or use a fresh clone instead of force-pushing.

## Product direction

A coordinator should eventually choose strategy, model and roles for each goal. Workers can request bounded child specialists. Critics challenge approaches before expensive work and review results against user requirements with concrete evidence and proposed fixes. Independent checks can veto approval. Preserve a history, cap retries, detect stalls and report uncertainty. The long-term goal is verified user outcomes under time, cost and permission limits.

## Completed offline baseline

Python 3.10+ standard library. Run python -m unittest -v, python demo.py and python team.py --key Space --action "move left" --max-chars 16. The original worker/critic loop and tests remain. The reusable Agent has a UUID, parent link, role, callable, count and lifecycle. Registry validates ancestry and limits. AgentFactory creates registered roles on demand. Task carries constraints. The coordinator validates a proposed plan before creating the execution team. Both the original demo and the planned team share orchestrator.run_rounds. The critic belongs to the writer while the verifier reports to the coordinator. A completed call can still return an unresolved result.

In Phase 2, planning.py accepts a proposal from an offline callable or a JSON example via team.py. A round requires one Writer, one Critic and one Verifier. Validation enforces the role list, dependency order, depth, revision ceiling and worst-case call budget. Each invocation also checks the shared cap.

## Phase 3 live mode

`team.py --provider openai` uses the OpenAI Responses API. Two independent GPT-6 Luna requests per generated round produce a hint and structured findings. Planning remains scripted. The code is synchronous and has no autonomous decomposition, arbitrary tools or frontend.

Keep tests offline. The ignored `.env.local` and `.originmind/` directory must stay out of Git. The SQLite ledger counts estimated usage for this checkout. Review current pricing in usage.py and the request limits in models.py together before changing models.

## Phase 4 review and correction

Both providers now use the same two-format verifier. Use `team.py --draft "Press J or K to jump."` to review a supplied first draft. Live mode skips the first generation request in this case. The new critic uses `OpenAIRoles.review`. Retain `critique` only as the Phase 3 comparison. The review records categories, exact quotes, fixes and an alternative. Any repeated draft ends the loop. A local check pass with unresolved criticism remains unaccepted.

`python evaluate.py` runs two offline sets. The three-case `--live` evaluation sends up to six paid requests. The sets are public development examples now. Use fresh labels and tasks for future generalization claims.

## Next milestones

1. Test a wider range of paraphrases and unsupported extra instructions on fresh tasks. Evaluate which corrections help the writer under equal budgets.
2. Compare single worker, self-review, independent review and review plus tests on the same tasks. Measure accuracy, false approvals, unnecessary revisions, cost and latency.
3. Add bounded parallel scheduling, shared project artifacts, verification of integrated results and persistence. Then expose progress via FastAPI and a React timeline. Defer infrastructure until justified.
