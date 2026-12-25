# First Orchestrator

Start with [Phase 1: Build a reusable Agent](PHASE_1.md). Can a reviewer catch a bad game hint and get it fixed?

Run from this folder with Python 3.10+ and no external packages.

    python demo.py
    python -m unittest -v

## Run the five-role team

    python team.py --key Space --action "move left" --max-chars 16

The planner requests a writer, a critic and an independent verifier. The coordinator creates them using the registry. The first draft omits the action. The revised hint fits exactly. Use --max-chars 1 to see an unresolved result (exit 1). Invalid arguments exit 2. Accepted runs exit 0.

See [the project handoff](HANDOFF.md) for current scope and design decisions.

## Read the code in this order

1. Open agent.py, then demo.py. The worker forgets to say what J does.
2. Follow run() in orchestrator.py. Feedback goes back to the worker. Both the critic and the verifier must approve. The loop stops on success, an unchanged draft or the revision limit.
3. Open test_orchestrator.py. Find the case where the reviewer approves a broken hint. The independent check catches the missing key.

The demo roles are scripted for this one task. They illustrate control flow and cannot understand arbitrary goals. An accepted result only means the configured checks passed.

## Your first exercise

Change the revised hint to "Press K to jump." Predict the outcome, run the demo and inspect the failed check. Restore J. Add a test for a hint exactly 45 characters long.

## Next milestones

- Validate proposed task dependencies and shared budgets.

- Replace the scripted worker and critic with separate model calls. Validate structured replies and record cost per run.
- Compare worker-only and reviewed answers on the same held-out tasks.
- Let a planner propose roles and task dependencies. Reject cycles and enforce a shared budget before starting children.
- Expose the recorded attempts through FastAPI and display them in a React timeline.

Keep credentials outside Git. Review staged changes with git diff --cached before committing.
