# The OriginMind Field Guide

How does a team of agents know when its work is done? Start with a hint
that says “Press J.” The key is right, but what will pressing it do?
Follow the [first review](01-agents.md) to see who notices the missing action.

Looking for a specific change on GitHub? The [branch guide](branches.md)
connects each branch to the problem it tackles and the lesson behind it.
Use [main](https://github.com/rehanhsn/OriginMind-ORCH/tree/main) to run the current examples.

## How do I use OriginMind in my own app?

The [Python SDK lesson](42-sdk.md) follows a $50 order through a draft,
a currency check and a separate shipping rule. After installing v0.6.0, run
`python -m originmind.examples.review` to try it. Use `result.verified_answer` when your application
requires an independent check.

[Can a corrected answer still fail a release check?](43-release-check.md)
shows how a separate application uses the installed SDK to catch stale
install commands across four real documents.

[What happens when a model call fails?](44-providers.md) follows one
paid draft through two local checks. Learn when a retry can spend money
and how to withhold an answer when a check cannot run.

[How do two providers handle the same tasks?](45-provider-comparison.md)
compares accuracy, latency and usage without scoring incomplete pairs.

## Try routing in v0.6.0

Would you rewrite “Tap F5 once to refresh page” if the task calls for one press?
In the [review lab](review-lab.md), switch from **Original** to **Near miss**.
To reproduce the results, install [OriginMind v0.6.0](https://pypi.org/project/originmind/0.6.0/)
in a Python 3.10+ virtual environment.

    python -m pip install originmind==0.6.0
    python -m originmind doctor
    python -m originmind unseen --pairs
    python -m originmind --metrics project-routing --case checkout

The first experiment kept all nine valid hints. [What changed?](38-meaning.md)
The second [times a checkout repair](36-run-metrics.md). Check whether the
[cart and receipt](35-project-routing.md) both handle the free shipping threshold.
After installation, both experiments run offline without a key.

## What else can I try?

| Question | Run | Look for |
| --- | --- | --- |
| [When does a critic help?](31-review.md) | `python -m originmind compare` | Which mistakes survive a basic check? What changes under an exact check? |
| [Where did the spare slots go?](32-capacity.md) | `python -m originmind capacity --brief interface --budget tight` | Count the specialists before comparing times. |

The lessons use `python -m app` from a checkout. For these experiments,
use `python -m originmind` from an installed package with the same arguments.

[Reference](guide.md) · [Commands](commands.md) · [Architecture](notes.md) · [Roadmap](roadmap.md) · [Repository](../README.md)

To install the toolkit and run the examples from any folder, start with
[From checkout to package](28-package.md).
For the release files, installation and verification steps, see
[First public release](29-release.md).
For a project that looks green despite a missing test, follow
[The test that never ran](30-discovery.md).

## The review desk

Run `python -m app.demo` from the checkout. Compare the writer's first
draft with the revision. Which part of the feedback changed the hint?

| Guide | Question |
| --- | --- |
| [One draft, two agents](01-agents.md) | How can one class play both writer and reviewer? |
| [Before the first call](02-planning.md) | Which plans would leave the team waiting forever? |
| [One model, two roles](03-models.md) | What changes when a model takes over the writing and review? |
| [Show the evidence](04-review.md) | Can the critic point to the words that need fixing? |
| [The cost of a second opinion](05-benchmarks.md) | When does another review improve the answer? |
| [When does a critic help?](31-review.md) | What does independent review add when a verifier already checks the answer? |

## Inside the team

Run `python -m app.delegate --workers 2 --delay-ms 100` and watch the
interface designer ask for help with layout and keyboard navigation.

| Guide | Question |
| --- | --- |
| [Who joins the team?](06-teams.md) | When should an agent delegate work? |
| [The critical path](07-parallel.md) | Why can four workers take as long as two? |
| [Where did the spare slots go?](32-capacity.md) | Did the team finish faster or do less work? |
| [What the team remembers](08-memory.md) | How can a new writer reuse a previous designer's work? |

## The test bench

Run `python -m app.integrate --execute`. The server responds successfully,
but the client receives no usable list. Follow the evidence to the two
settings responsible for three failures.

| Guide | Question |
| --- | --- |
| [When interfaces disagree](09-verification.md) | Who decides whether an ID should be called `id` or `user_id`? |
| [Why HTTP 200 can still fail](10-execution.md) | How can a successful request produce a broken result? |
| [A fix that survives a rename](11-repair.md) | Will a proposed patch still work when the field name changes? |

## The decision behind the workflow

[How much review is enough?](12-routing.md) brings the three examples
together. Try a decision without running the selected workflow.

```sh
python -m app.route --draft "Press J twice to jump." --plan
```

The router compares previous results and estimates the work each strategy
could require. Remove `--plan` to see what happens to the word “twice.”

[Who should check a hint the team has never seen?](33-unseen.md) follows
one key through four routes. From the current checkout, try
`python -m app unseen --case map-repeat`. Compare it with `map-once` to
see which instruction needs another check.

[When should a writer leave a hint alone?](34-wording.md) changes one
detail in each of nine pairs. Run `python -m app unseen --pairs` to see
which valid drafts survive unchanged. Add `--templates` to replay v0.4.0 from the current checkout.

[Which repair should run first?](35-project-routing.md) follows a cart and
receipt that agree on the wrong fee. Compare six small projects and replay
a real two-file OriginMind repair from Git history.

[What did this run cost?](36-run-metrics.md) shows why four strategies
can share three model requests. Measure the time spent in tests and see
which token counts contribute to the estimate.

[When is a model worth asking for a second opinion?](37-live-routing.md)
compares the local router with an optional model decision. Both choose
before any reviewer responds. Try `python -m app live-routing` offline.

[Did the instruction change?](38-meaning.md) asks whether “store the document”
means “save document.” Compare seven pairs from the v0.5.0
checkout with `python -m app unseen --meaning`.

[When should the router trust a draft?](39-confidence.md) shows what
five observations can tell you. [What if a passing project still has a bug?](40-recovery.md)
separates a challenge from a final grade. [Did more review actually help?](41-reliability.md)
compares 64 hints, six built-in projects and 50 seeded faults.

## From a brief to a plan

[What has to happen first?](13-plans.md) follows a request through the
planner. See how a model can propose roles, dependencies and checks, then
watch Python decide which steps can run locally.

[When plans meet reality](14-recovery.md) shows what happens when three
API checks fail. Save the successful work, repair one task and see when
the next task becomes eligible.

[What worked last time?](15-lessons.md) follows the same repair across
three runs. See how a past failure can change which task goes first.

[Does the lesson travel?](16-transfer.md) compares two teams with one
retry left. Only one team has seen a related portfolio brief before.

[Does learning actually help?](17-learning.md) runs the same outages
with no history, exact matches and related experience. Find the case
where the strongest past evidence leads to the wrong choice.

[When should we trust experience?](18-confidence.md) adds a fourth
policy and shows what changes when the latest retry contradicts the
earlier ones.

[What changed?](19-environment.md) follows a dependency change across
two releases. See when separating their histories helps and what happens
when an outage changes without a visible signal.

[When reality disagrees](20-runtime.md) follows a trusted retry that
fails. Watch the runner reconsider its next choice and compare all six
strategies on the same recovery budget.

[A checkout of its own](21-projects.md) takes the agents into a local Python
project. Watch them reproduce a failure, try a small fix and return a patch
for human review.

[From report to repair](22-bugs.md) starts with a plain-language bug
report. See how local agents narrow the search, a model proposes a change
and a failing test sends the proposal back for another attempt.

[One problem, many files](23-coordination.md) follows a cart and receipt
that both calculate shipping. See how competing edits are tested together
and how the team checks a new regression test against the original code.

[Beyond the expression](24-definitions.md) starts with a missing packing
module. Follow a function, a class and an import from a writer's proposal
through two independent test runs.

[One feature, many modules](25-features.md) connects a box counter to a
shipping calculator. Learn how the team checks imports, runs the combined
feature and spots code that a passing suite never called.

[What did the tests miss?](26-challenge.md) adds one item to a full box.
See how an independent test writer exposes a rounding mistake that the
original shipping tests missed.

[Fix the code, keep the tests](27-repair.md) follows the failed shipping
case back to the implementation agent. The next proposal must pass the same
tests and show that they still catch the rounding mistake.
