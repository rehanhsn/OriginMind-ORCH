# OriginMind guide

Which workflow fits your task? If you have a hint to check, start with
[routing](12-routing.md). If a test suite passed but you suspect it skipped
a file, start with [test discovery](30-discovery.md). To find the change
on GitHub, use the [branch guide](branches.md).

To integrate the development build into a Python application, follow the
[SDK example](42-sdk.md). It shows how to supply your own checks and
decide which answers to display.

Start with the [v0.5.0 routing experiments](README.md#try-routing-in-v050).
This guide uses checkout commands and repository paths. For the installed
command, user data and local builds, see [From checkout to package](28-package.md).

[How it works](#how-it-works) · [Usage](#usage) · [Live mode](#live-mode-paid) · [Results](#results) · [Code layout](#code-layout) · [Reset](#reset-saved-projects) · [Troubleshooting](#troubleshooting) · [Security](#data-and-security)

## How it works

### What does the team check?

An *agent* is a function with a name and a role. A writer drafts a hint.
A critic reviews it. The *verifier* applies fixed rules and can reject a
hint the critic approved. A *call budget* limits how often agents can act.

For an API, the team agrees on a *contract*. Which endpoint should the
client call? Which field should it read? What type should that field have?
A server can return HTTP 200 and still [break that agreement](10-execution.md).

### Router paths

The router chooses between three kinds of task. Not all of them use the loop above.

```mermaid
flowchart TD
    G[A supported task] --> R[Router]
    R --> H{Hint strategy}
    R --> P[Portfolio brief: delegate]
    R --> U[Demo user API: verify, execute, repair]
    H -- A, B or C --> N[Returned without a final check]
    H -- D --> HC{Verifier passes?}
    U --> UC{Checks pass?}
    HC -- no --> X[Unresolved]
    HC -- yes --> OK[Accepted]
    UC -- no --> X
    UC -- yes --> OK
    P --> B[Brief returned, not independently checked]
```

One example of each:

- **Control hint:** a short game instruction, such as "Press J to jump."
- **Portfolio brief:** a short plan for a portfolio page, such as "Plan introduction and contact".
- **Demo user API:** a built-in user list, requested with text such as "Test API".

> **Portfolio topics are limited.** Offline mode recognizes only `introduction`, `contact`, `project cards` and `keyboard navigation`. Other topics or requirements can be missed.

Each path can also be run directly.

### Router strategies

| Strategy | Name in output | What runs | Chosen for | Step limit ("step ceiling" in output) |
| --- | --- | --- | --- | ---: |
| A | Worker | The draft as given | A standard format: "Press J to jump." or "J: jump" | 1 |
| B | Self-review | Self-check, rewrite if needed | Missing or too long (`literal gap` in output), as in "Press J." | 3 |
| C | Critic | Independent review, rewrite if needed | Warnings in the instruction, such as "never" or "might" | 3 |
| D | Critic + checks | Review, verifier, rewrite, recheck | Any other wording, such as "Press J twice to jump." | 5 |

A **step** counts the starting draft, a review, a check, a rewrite or a recheck.
The table describes the saved profile. The router also sends
[recognized one-key paraphrases](34-wording.md) to A. This preserves the
original wording without changing the verifier's exact format rules.

From the current checkout, run `python -m app unseen --case map-repeat`
to [compare a decision with the alternatives](33-unseen.md). For your
own hint, use `python -m app run --draft "Press J twice to jump." --trace`.
The trace records the selected route only.

For code changes, try `python -m app project-routing --case checkout`.
Compare [three repair strategies and the router](35-project-routing.md)
on the same files before a separate test grades each choice.

Place `--metrics` before the command to [measure time and usage](36-run-metrics.md).
Try `python -m app --metrics project-routing` to see how many suites the
comparison actually runs when strategies share the same tests.

Run `python -m app live-routing --case map-repeat` to see which review
the local router chose. The [live routing lesson](37-live-routing.md)
explains how to compare it with a model on the same draft.

### Design rules

- Call budgets are checked before a team is created, and retries are capped.
- The review loop stops when a draft stops changing.
- Unfinished work is reported as unresolved.
- A failed run leaves the last saved version unchanged.
- The router shows which workflow it chose and why, and keeps stronger saved project checks.

### Inside OriginMind

Explore the [OriginMind Field Guide](README.md) by topic.

| Component | What it does | Field Guide |
| --- | --- | --- |
| Agents and planning | Checks roles, dependencies and call limits before creating a team | [One draft, two agents](01-agents.md), [Before the first call](02-planning.md) |
| Review | The critic quotes problems; a separate verifier applies fixed rules | [Show the evidence](04-review.md) |
| Live models | Optional OpenAI writer and critic | [One model, two roles](03-models.md) |
| Benchmarks | Compares four review strategies | [The cost of a second opinion](05-benchmarks.md) |
| Delegation | Agents request specialists, optionally in parallel | [Who joins the team?](06-teams.md), [The critical path](07-parallel.md) |
| Memory | Saves versions in local SQLite, as unencrypted text | [What the team remembers](08-memory.md) |
| Verification and execution | Finds interface conflicts, then tests a temporary local API and database | [When interfaces disagree](09-verification.md), [Why HTTP 200 can still fail](10-execution.md) |
| Code repair | Rewrites one restricted function and saves it only if tests pass. Not a general sandbox | [A fix that survives a rename](11-repair.md) |
| Routing | Picks a strategy from task type, benchmark data, budget and saved checks | [How much review is enough?](12-routing.md) |


## Usage

For a local Python directory, start with `python -m app.project .`.
[A checkout of its own](21-projects.md) explains how to inspect files,
run a trusted unittest suite and review a candidate change.
To start from a bug description, see [From report to repair](22-bugs.md).
For a repair that spans several modules, see [One problem, many files](23-coordination.md).
To add tested functions, classes and imports, see [Beyond the expression](24-definitions.md).
To connect two to four modules and verify calls across files, see [One feature, many modules](25-features.md).
To generate edge cases and check which mistakes they catch, see [What did the tests miss?](26-challenge.md).
To retry a feature while keeping the tests fixed, see [Fix the code, keep the tests](27-repair.md).

Add `--learn practice` to a recovery run to [learn from past repairs](15-lessons.md).
Use the same profile for related runs and a new one for a fresh history.
For [related portfolio briefs](16-transfer.md), include `--transfer` on
both the earlier run and the new run to share evidence about recoveries.

To keep completed work and revisit a failed task, add `--run --replan offline`
to a plan preview. See [When plans meet reality](14-recovery.md) for a
checkpoint you can reopen.

For a request with multiple tasks, [preview a plan](13-plans.md) with
`python -m app.plan "Verify API contract then test API"`. The offline planner
uses a small command grammar. The optional OpenAI planner accepts free text.

Run from the repository root.

| Task | Command |
| --- | --- |
| Preview a routing decision | `python -m app.route --draft "Press J." --plan` |
| Improve a sample game hint | `python -m app.team --draft "Press J or K to jump."` |
| Build a portfolio brief | `python -m app.delegate --workers 2` |
| Fix the sample conflicts | `python -m app.integrate` |
| Test the demo API | `python -m app.integrate --execute` |
| Repair the demo function and save it | `python -m app.integrate --repair-code offline --project lab` |
| View history (after the row above) | `python -m app.workspace lab --history` |
| Compare review strategies | `python -m app.benchmark` |

| Option | Works with | Effect |
| --- | --- | --- |
| `--json` | `delegate`, `integrate`, `benchmark`, `workspace` | Detailed output |
| `--max-calls N` | `team`, `delegate`, `route` | Caps agent calls |
| `--project NAME` | `delegate`, `integrate`, `route` | Saves and reuses work |
| `--plan` | `route` | Previews the decision |
| `--plan FILE` | `team` | Loads a plan from a file |
| `--workers N` | `delegate`, `route` | Runs independent calls at the same time (`delegate` 1 to 8, `route` 1 to 3) |

More in the [command reference](commands.md).

### Sample output

`python -m app.route --draft "Press J."` (self-review, so no final verifier):

```text
Selected Self-review | literal gap | 12/12 successful training examples. Lowest step ceiling among leaders, up to 3 steps.
Steps used: 3
Press J to jump.
```

`12/12` means self-review succeeded on all 12 saved training examples of this type. It is not a score for your draft.

`python -m app.integrate --repair-code offline --project lab`, first run (shortened):

```text
Code trial 0 | 4 failed
Code trial 1 | 0 failed
Code: passed | offline proposals: 1
Saved lab v1
```

### Exit codes

| Command | `0` | `1` | `2` | `3` |
| --- | --- | --- | --- | --- |
| `doctor` | Healthy or warnings | A check failed | Invalid arguments | Not used |
| `project` | Preview, passed or ready for review | Failed, unresolved or no requested patch | Input or discovery problem | Timeout, model or storage failure |
| `team`, `route`, `integrate` | Success or preview | Unresolved | Invalid input | Key, API, budget or runtime failure |
| `delegate`, `workspace` | Completed | Not used | Invalid input | Runtime failure |
| `evaluate`, `benchmark` | Run finished, **not** that every case passed | Not used | Invalid arguments | Runtime failure |

`app.demo` prints `ACCEPTED` or `UNRESOLVED`; do not rely on its exit code, which is `0` even when unresolved.

### Add your own agent

An `Agent` wraps a Python function. Save this as `my_agent.py` in the root and run `python my_agent.py`:

```python
from app.agent import Agent
from app.demo import GOAL, critic, verify
from app.orchestrator import run

def my_writer(goal, previous, feedback):
    return "Press J to jump." if feedback else "Press J."

history = run(GOAL, Agent("Writer", my_writer).run,
              Agent("Critic", critic).run, verify)
for attempt in history:
    print(attempt.draft, attempt.accepted)
```

It prints a rejected first draft, then an accepted one. To try another model, call it inside your function.

## Live mode (paid)

For the Python SDK, see [live providers](44-providers.md). The SDK can
send tasks to OpenAI or Anthropic. The CLI commands below use OpenAI.

> **Privacy:** live mode sends task data to OpenAI. Code repair sends source and failed checks. Do not use sensitive data unless you accept that.

The model is `gpt-6-luna`, set in `app/models.py`. Set `OPENAI_API_KEY` in your environment, or create `.env.local` in the root with this one line:

```text
OPENAI_API_KEY=your-key
```

> **Note:** the live commands are untested.

| Task | Command |
| --- | --- |
| Hint team, one round | `python -m app.team --provider openai --max-revisions 0 --max-calls 5` |
| Portfolio delegation | `python -m app.delegate --provider openai` |
| Demo function repair | `python -m app.integrate --repair-code openai` |
| Critic comparison | `python -m app.evaluate --live` |
| Strategy comparison | `python -m app.benchmark --live` |

To send saved project context during delegation, you must also pass `--share-memory`.

Local limits are 6 requests and $0.01 per run, $0.20 per day and $5 per month. They are estimates, not a billing cap. See [costs](03-models.md).

## Results

Run `python -m app.learning_eval` to [compare six learning policies](20-runtime.md)
on matched portfolio outages. Use `--json` to inspect individual choices.
For the original three policies, see [Does learning actually help?](17-learning.md).

Offline run on 26 Dec 2026, commit `6ae081f`. **148 of 148 tests passed.**

| Review strategy (60 cases) | Success | Wrongly marked OK | Rewrites (unneeded) |
| --- | ---: | ---: | ---: |
| A: writer only | 20 | not reviewed | 0 |
| B: self-review | 40 | 20 | 20 (0) |
| C: independent critic | 55 | 5 | 40 (5) |
| D: critic and verifier | 60 | 0 | 50 (10) |

| Comparison | Baseline | Compared with |
| --- | --- | --- |
| [Steps](#router-strategies) across 24 test cases, always D vs. router (both solved all 24) | 112 | 60 |
| Critic on development examples (baseline vs. evidence review) | 9/18 | 18/18 |
| Critic on a separate check set (baseline vs. evidence review) | 4/8 | 6/8 |
| 1 vs. 2 workers, 100 ms simulated delay, one run each | 703 ms | 504 ms |

The 18/18 is on public examples used during development, so it does not show how the critic handles new input. To reproduce:

```sh
python -m unittest -q
python -m app.benchmark
python -m app.routing_eval
python -m app.evaluate
python -m app.delegate --workers 1 --delay-ms 100
python -m app.delegate --workers 2 --delay-ms 100
```

## Code layout

Guides are in `docs/`, sample inputs in `examples/` and tests in `tests/`.

| File in `app/` | Job |
| --- | --- |
| `agent.py`, `registry.py` | Create and track agents |
| `orchestrator.py` | Run the review loop |
| `planning.py` | Validate plans |
| `team.py`, `demo.py` | Hint team and demo |
| `critic.py`, `evaluate.py` | Review drafts and measure the critic |
| `models.py`, `usage.py` | OpenAI adapter and spending limits |
| `metrics.py` | Measure elapsed time and summarize confirmed usage and pending reservations by role |
| `benchmark.py`, `benchmark_cases.py` | Compare strategies |
| `delegation.py`, `delegate.py` | Build and run agent trees |
| `workspace.py` | Versioned storage |
| `integration.py`, `integrate.py` | Check contracts and publish |
| `execution.py`, `user_service.py` | Runtime checks on a test service |
| `code_repair.py` | Repair one function |
| `routing.py`, `route.py` | Choose and run a workflow |
| `wording.py` | Match a complete one-key instruction before deciding to rewrite it |
| `task_plan.py`, `plan.py` | Interpret a brief, validate dependencies and preview a task plan |
| `recovery.py` | Save progress, choose a recovery action and recheck dependencies |
| `lessons.py` | Rank eligible fixes using exact history or overlapping portfolio topics |
| `environment.py` | Detect local changes and keep recovery lessons separate by environment |
| `runtime.py` | Compare predictions with outcomes and reconsider matching failures |
| `project.py` | Coordinate inspection, scoped edits, test runs and patch review |
| `bug.py` | Rank relevant expressions, validate model proposals and retry with test evidence |
| `coordinate.py` | Assign edits by file, compare conflicting proposals and build regression tests |
| `definitions.py` | Review new functions, classes and imports and check previously blocked tests |
| `feature.py` | Check cross-file calls, order module edits and identify new code to exercise |
| `challenge.py` | Generate independent test cases and compare suites on temporary faults |
| `project_files.py`, `project_tests.py` | Stage disposable copies and report unittest results |
| `learning_eval.py` | Compare recovery decisions with and without prior experience |
| `routing_eval.py`, `routing_profile.json` | Evaluate the router and store its data |
| `unseen.py`, `unseen_cases.py` | Compare choices on new goals and measure extra work against the cheapest correct route |
| `live_routing.py` | Compare local and model decisions before sharing the work of four review strategies |
| `project_routing.py`, `project_cases.py` | Compare edits on temporary project copies and check the result against a separate test |

If you used an earlier branch, `python integrate.py` is now `python -m app.integrate`.

## Reset saved projects

Saved projects affect later runs. Use a new `--project` name for a fresh start, or delete only the project database:

```sh
rm .originmind/projects.sqlite3        # macOS or Linux
del .originmind\projects.sqlite3       # Windows Command Prompt (untested)
```

This erases all saved projects and history. Do not delete the whole `.originmind/` folder: it also holds the spending record used by the local limits.

## Troubleshooting

Start with `python -m app doctor` or `originmind doctor` on 0.2.0 or newer.
Add a path to [check test discovery](30-discovery.md) without running the project.

| Problem | Try |
| --- | --- |
| `No module named app` | Run from the repository root |
| HTTP 401 | Check that the key is valid and not expired |
| HTTP 429 | Check rate limits and credits |
| `UNRESOLVED` | Read the failed checks |

## Data and security

Local data stays in `.originmind/`, which Git ignores along with `.env.local`. Never commit API keys.
