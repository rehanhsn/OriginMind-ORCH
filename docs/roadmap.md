# Roadmap

These are plans, not current features.

## Suggested path to a first Python release

1. **From checkout to package** — define the package and command-line
   entry point, include the routing profile and example data, and move
   writable history and usage files to a user data directory. Build a
   wheel and source archive. Install both in fresh environments and run
   the offline examples outside the repository.
2. **First public release** — check the distribution name and version,
   test supported Python versions, inspect the archives for accidental
   files and rehearse installation from a test index. With release
   approval, publish to PyPI, attach the artifacts to a GitHub release
   and verify a fresh install.

## Next milestones

1. Compare verification alone with independent review on new tasks.
2. Measure the effect of unused branch capacity on matched workloads, keeping the current benchmarks as regression checks.
3. Test routing on new task patterns and consider a progress timeline.

## Direction

- A coordinator that chooses strategy, model and roles for each goal.
- Workers that request specialists within limits.
- Critics that challenge an approach before expensive work and review results with concrete evidence and fixes.
- Independent checks that can veto approval.
- Saved history, capped retries, stall detection and honest reporting of uncertainty.

The long-term aim is results verified for the user within time, cost and permission limits.

## Any model

Run with any model through one interface, test each the same way and publish accuracy, speed and cost, including a comparison on new tasks. Equal performance cannot be promised.
