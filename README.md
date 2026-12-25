# First Orchestrator

Project First is an offline Python experiment in coordinating a writer, a critic and an independent verifier.

- [Phase 1 · Build a reusable Agent](PHASE_1.md) follows a draft through two rounds of review.
- [Phase 2 · Validate a plan before running it](PHASE_2.md) follows dependencies, rejects cycles and counts calls.

Run from this folder with Python 3.10+ and no external packages.

    python demo.py
    python -m unittest -v

## Run the five-role team

    python team.py --key Space --action "move left" --max-chars 16

The planner requests a writer, a critic and an independent verifier. The coordinator creates them using the registry. The first draft omits the action. The revised hint fits exactly. Use --max-chars 1 to see an unresolved result (exit 1). Invalid arguments exit 2. Accepted runs exit 0.

## Try two different plans

    python team.py --plan examples/verify-first.json --max-calls 8
    python team.py --plan examples/cycle.json

The first plan lists the writer last. Dependencies put it first at execution time.
The second plan deliberately fails with exit 2 because its reviewers wait on each other.
The team reserves enough capacity for all proposed rounds before creating the writer.
The default cap is 20 agent calls. Use `python team.py --help` for the other limits.

See [the project handoff](HANDOFF.md) for current scope and design decisions.

## Read the code in this order

1. Open agent.py, then demo.py. The worker forgets to say what J does.
2. Follow run() in orchestrator.py. Feedback goes back to the worker. Both the critic and the verifier must approve. The loop stops on success, an unchanged draft or the revision limit.
3. Open test_orchestrator.py. Find the case where the reviewer approves a broken hint. The independent check catches the missing key.

The demo roles are scripted for this one task. They illustrate control flow and cannot understand arbitrary goals. An accepted result only means the configured checks passed.

## Your first exercise

Change the revised hint to "Press K to jump." Predict the outcome, run the demo and inspect the failed check. Restore J. Add a test for a hint exactly 45 characters long.

## Next milestones

- Replace the scripted worker and critic with separate model calls. Validate structured replies and record cost per run.
- Compare worker-only and reviewed answers on the same held-out tasks.
- Expand beyond the three required steps once we can measure how different teams perform.
- Expose the recorded attempts through FastAPI and display them in a React timeline.

Keep credentials outside Git. Review staged changes with git diff --cached before committing.
