# What changed?

A repair has passed three times. Today a dependency changed. Should
the runner still reuse the repair without asking the planner?

The environment policy checks which earlier results apply before
using the [confidence rules](18-confidence.md). A new setup gets a fresh
history. Returning to a previous setup restores its own lessons.

## Watch the runner switch histories

Use a fresh profile. Run the first command three times to collect three
verified repairs. Then run the second and third commands once each.

    python -m app.plan "Test API" --run --replan offline --learn studio --environment --workers 2
    python -m app.plan "Test API" --run --replan offline --learn studio --environment --workers 3
    python -m app.plan "Test API" --run --replan offline --learn studio --environment --workers 2

| Run | Environment line | Decision |
| --- | --- | --- |
| First | First run | Ask the offline planner |
| Second and third | Unchanged | Collect evidence and favor the repair |
| Fourth | Workers changed, no matching history | Ask the planner again |
| Fifth | Workers changed, matching history available | Reuse the two-worker repair and retest |

Worker count was already part of exact matching. This example makes
the change visible. The dependency comparison below tests a signal
the four older policies ignore.

## What the runner can observe

At the start of a recovery run, [environment.py](../app/environment.py)
computes fingerprints for four groups.

- **Runtime** includes Python implementation and version, platform,
  machine architecture and SQLite version.
- **Workers** records the configured worker count.
- **Code** covers the names and contents of top-level Python files in `app/`.
- **Dependencies** covers root-level `pyproject.toml`, `requirements.txt`,
  `poetry.lock`, `uv.lock` and `Pipfile.lock`, including missing files.

The local recovery database keeps hashes for the last observed setup
per profile. A combined fingerprint separates both exact and related
lessons. Old records without a fingerprint stay available to the earlier
policies. Environment tracking does not read credentials or send file
contents or hashes to the planner. Checkpoints still contain plan data
and outputs. Use a new checkpoint name after changing the environment.

The [runner](../app/recovery.py) reports changed groups, whether this is
the profile's first observation and whether the current setup has any
lessons. An individual task still needs matching evidence. New conditions
never grant an extra retry or waive verification.

## Compare five policies

This chapter covers the first five policies. The command also runs
[runtime monitoring](20-runtime.md) and two additional comparisons.

    python -m app.learning_eval
    python -m app.learning_eval --json

The [offline benchmark](../app/learning_eval.py) runs 40 plans per
policy, excluding training. Every scored run gets its own temporary
database. The simulated releases use different version strings in a
temporary requirements file. Nothing is installed. Outages are scripted
and successful retries execute local portfolio workflows.

| Successful retries | None | Exact | Transfer | Confidence | Environment |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original comparison | 7/12 | 8/12 | 9/12 | 8/12 | 8/12 |
| Consistent history | 4/8 | 4/8 | 4/8 | 4/8 | 4/8 |
| Contradictory history | 4/8 | 4/8 | 4/8 | 4/8 | 4/8 |
| Unseen release | 4/8 | 4/8 | 4/8 | 4/8 | 4/8 |
| Two known releases | 2/4 | 2/4 | 2/4 | 2/4 | 4/4 |

**Unseen release.** Train on A and change the manifest to B. The
environment policy has no B history. It falls back to task order,
winning one of each pair of retries. This helps when the outage moves
and costs a retry when the old choice still works.

**Two known releases.** Train on A, then on B with opposite outcomes.
Test each version in both task orders. Older policies mix the observations.
The new policy retrieves three matching passes for the right task in each
version. Inspect `environments["known releases"].rows` in JSON and compare
`release`, `environment`, `history` and `retried`.

**Silent reversal.** In the consistent-history challenge the failure can
move while all observed inputs stay the same. The environment policy
still loses both exact reversed trials. It cannot detect an unrecorded
service change, a change midway through a run or a package update that
leaves the tracked inputs unchanged. Conversely, even a comment edit
can cause a fresh history. The results describe these controlled cases.

[Environment tests](../tests/test_environment.py) · [Benchmark tests](../tests/test_learning_eval.py)

---

[Previous ← When should we trust experience?](18-confidence.md) | [Field Guide](README.md) | [Next → When reality disagrees](20-runtime.md)
