# Commands

## Which command should I use?

Use Python 3.10 or newer. Pick the column that matches your setup.

| Goal | [Installed package](28-package.md) | From the repository root |
| --- | --- | --- |
| Check the installation | `originmind doctor` | `python -m app doctor` |
| Check a shipping quote with the [SDK](42-sdk.md) | `python -m originmind.examples.review` | `python -m examples.review` |
| Test the [provider grader](45-provider-comparison.md) offline | `originmind providers` | `python -m app providers` |
| Compare review strategies | `originmind compare` | `python -m app compare` |
| Count available specialists | `originmind capacity --brief interface --budget tight` | `python -m app capacity --brief interface --budget tight` |

The rest of this page uses checkout commands. If you installed the package,
run `originmind --help` to see its commands. Try `originmind example repair`
for a self-contained exercise or `originmind project .` to inspect the
current directory.

## What did this run cost?

    python -m app --metrics run --draft "Press J twice to jump." --trace
    python -m app --metrics unseen --pairs
    python -m app --metrics-json project-routing --case checkout --json

From the current checkout, put the metrics flag before the command.
The [run report](36-run-metrics.md) goes to standard error. With
`--metrics-json`, parse its last line as JSON. The original command keeps
its output and exit status. These examples use no paid API calls.

## Check the installation and test layout

    python -m app doctor
    python -m app doctor ../shop --json

The optional path adds a static project check. See
[The test that never ran](30-discovery.md) for the equivalent installed commands.

## Inspect and test a local Python project

    python -m app.project .
    python -m examples.project
    python -m app.project . --run

The first command only inspects files. The example runs a small shipping
project in a temporary folder. Use `--run` only with trusted code because
tests execute with your local permissions. See [A checkout of its own](21-projects.md).

## Start with a bug report

    python -m examples.diagnose
    python -m app.project ../shop --bug "Shipping should be free at exactly 50" --run

The first command uses scripted proposals and real tests. The second
runs tests in a trusted local project and previews the model input.
Read [From report to repair](22-bugs.md) before enabling paid source sharing.

## Coordinate a change across files

    python -m examples.checkout
    python -m app.project ../shop --bug "Cart and receipt should waive shipping at 50" --coordinate --run --json

The example compares two scripted alternatives. The second command runs
a trusted project's tests and previews the sites locally. Read
[One problem, many files](23-coordination.md) before enabling paid sharing.

## Add functions and classes

    python -m examples.packing
    python -m app.project ../shop --feature "Add boxes(units, capacity) and Packer(capacity) with count(self, units)" --module packing.py --run --json

The example is offline. The second command previews a request using your
trusted project's failing tests. See [Beyond the expression](24-definitions.md)
for the test fixture, supported syntax and paid option.

## Connect a feature across files

    python -m examples.shipping
    python -m app.project ../shipping-demo --feature "Add boxes(units, capacity) and Shipping(capacity, rate) with fee(self, units) charging per box" --module packing.py --module shipping.py --run --json

The first command runs a free example. For the second, create the test
fixture in [One feature, many modules](25-features.md) and preview the request.

## Challenge a passing function

    python -m examples.edges
    python -m app.project ../edge-demo --challenge packing.py:boxes --contract "Return the fewest whole boxes needed. Reject nonpositive capacity with ValueError." --run --json

The example is free. For the local preview, create the fixture in
[What did the tests miss?](26-challenge.md). That lesson also explains
the optional paid test request and how to challenge a newly generated feature.

## Repair a feature against the same tests

    python -m examples.repair

The free example starts with a rounding error. See
[Fix the code, keep the tests](27-repair.md) for the local preview and
the optional live retry budget.

## Break a request into tasks

    python -m app.plan "Plan introduction and contact alongside verify API contract then test API"
    python -m app.plan "Verify API contract then test API" --run
    python -m app.plan "Verify API contract then test API" --json

The default is a free preview. See [What has to happen first?](13-plans.md)
for the optional paid planner, review rules and limits.

## Recover a failed task

    python -m app.plan "Plan introduction alongside Test API then Repair client extractor" --run --replan offline

Add `--json` to inspect the evidence and revised steps. See
[When plans meet reality](14-recovery.md) to pause and resume the same run.

## Learn from earlier repairs

    python -m app.plan "Test API" --run --replan offline --learn practice

Run three times with the same profile. [What worked last time?](15-lessons.md)
explains when the planner can reuse a choice and why checks still run.

## Compare related portfolio tasks

    python -m examples.transfer

This offline example simulates initial outages and executes real retries
in temporary storage. See [Does the lesson travel?](16-transfer.md) for
the scoring rule and the `--transfer` option.

## Compare learning policies

    python -m app.learning_eval
    python -m app.learning_eval --json

Run all six policies offline in temporary databases. The
[benchmark walkthrough](17-learning.md) separates unfamiliar tasks
from familiar ones and explains why retry and plan scores differ.

## Check whether a repair has earned trust

    python -m app.plan "Test API" --run --replan offline --learn practice --confidence

Use a fresh profile and repeat four times. [When should we trust experience?](18-confidence.md)
explains each verdict and the two extra benchmark challenges.

## Track environment changes

    python -m app.plan "Test API" --run --replan offline --learn studio --environment --workers 2

Switch to three workers, then return to two. [What changed?](19-environment.md)
shows how to read the environment report and compare releases.

## Monitor a running plan

    python -m app.plan "Test API" --run --replan offline --learn studio --monitor

Read [When reality disagrees](20-runtime.md) to compare expected and
observed outcomes. Add `--json` for the full trace.

## Choose a workflow

    python -m app.route --draft "Press J." --plan
    python -m app.route "Plan introduction and contact" --workers 2
    python -m app.route "Verify API contract" --static-only
    python -m app.route "Test API"
    python -m app.route "Repair client extractor"
    python -m app.routing_eval

Add `--plan` to any `app.route` command to preview the decision as JSON.
See [Routing](12-routing.md) for supported goals and budgets.

## Which route works on a new hint?

These commands require v0.4.0 or newer. Run them from the repository root or replace
`python -m app` with `python -m originmind` after [installing a local build](28-package.md#install-a-local-build).

    python -m app run --key F1 --action "show or hide map" --draft "Tap F1 twice to show or hide map." --trace
    python -m app unseen
    python -m app unseen --case map-repeat
    python -m app unseen --pairs
    python -m app unseen --max-steps 3 --json

`--trace` runs one route for your draft. If the budget blocks it,
the trace has a null result and the command exits with status 2.
`unseen` runs a comparison, so blocked rows count towards the report
and a completed comparison exits successfully.
See [the unfamiliar hints](33-unseen.md) for the scoring rules.
Use [the paired examples](34-wording.md) to compare unnecessary rewrites
and incorrect drafts kept unchanged.

## Did the instruction change?

From the current checkout, compare the v0.4.0 templates with
[semantic verification](38-meaning.md). These flags first shipped in v0.5.0.

    python -m app unseen --meaning --templates
    python -m app unseen --meaning
    python -m app unseen --case store-valid
    python -m app unseen --case store-invalid

## When should an agent ask for another check?

    python -m app run --draft "Maybe press J to jump." --adaptive --trace
    python -m app run --draft "J: jump" --min-confidence 0.9 --plan
    python -m app project-routing --adaptive --case rounding --attempts 2
    python -m app reliability --projects --check
    python -m app --metrics-json reliability --json

See [confidence](39-confidence.md), [repair limits](40-recovery.md) and
[the field benchmark](41-reliability.md). These commands run offline
from the v0.5.0 checkout.

## Would a model choose the same review?

    python -m app live-routing --case map-repeat
    python -m app live-routing --case map-once --json

The default is offline. Add `--live` to send one built-in example to
OpenAI for up to six paid requests. Use `--metrics` before the command
for token and cost totals. See [the comparison](37-live-routing.md)
for the grading rules and what happens if the model returns no answer.

## Which repair should run first?

    python -m app project-routing
    python -m app project-routing --case receipt --json
    python tools/replay_routing.py

The first two commands use built-in cases. The replay needs the checkout
and its Git history. A completed comparison exits successfully even if a
policy missed a bug. Check each result's `status` in the JSON report.
See [project routing](35-project-routing.md) to compare proposed edits on
a trusted local project with a separate grading test.

## Repair the client extractor

    python -m app.integrate --repair-code offline --project extractor-lab
    python -m app.integrate --project extractor-lab --id-field member_key
    python -m app.workspace extractor-lab --version 1 --json

The offline writer supplies a scripted fix. The second run reuses the saved
Python function against a different ID field. The [code repair guide](11-repair.md)
explains the restricted source format, rollback and optional paid OpenAI mode.

## Watch a passing contract fail during execution

    python -m app.integrate --execute --max-repairs 0
    python -m app.integrate --execute
    python -m app.integrate --execute --project users-lab --json

The first run deliberately exits 1. The second repairs two settings and
repeats all six checks. The third stores the evidence and working settings
in a named project. These commands use a temporary loopback HTTP server,
synthetic user IDs and an in-memory SQLite database. No API key is needed.

## Catch a disagreement between specialists

    python -m app.integrate
    python -m app.integrate --spec examples/ambiguous.json
    python -m app.integrate --spec examples/ambiguous.json --id-field user_id

The first command corrects three interface fields. The second deliberately
stops with exit 1 because the ID naming rule is missing. The third supplies
the decision and verifies the correction. Use `--project users` to save a
verified revision. This offline example checks structured proposals only.

## Reuse a specialist's work in a later run

    python -m app.delegate --project portfolio --audience recruiters --workers 2
    python -m app.delegate --project portfolio "Plan the introduction and contact"
    python -m app.workspace portfolio --history
    python -m app.workspace portfolio --version 1

Watch the copywriter reuse the content designer's introduction. Named projects
save goals and answers locally in plain text inside an ignored SQLite database.
Without `--project`, runs remain independent. [Read the workspace guide](08-memory.md)
for audience changes, individual artifacts, conflicts and optional live use.

## Compare sequential and parallel work

    python -m app.delegate --workers 1 --delay-ms 100
    python -m app.delegate --workers 2 --delay-ms 100

Both commands run offline. Each call simulates 100 ms of waiting. Compare
the elapsed time and peak active calls printed below the tree. One worker
is the default. Remove the delay to run without simulated waiting.

## Measure unused branch capacity

    python -m app capacity
    python -m app capacity --brief interface --budget tight --delay-ms 50
    python -m app capacity --json

Compare serial reuse, even shares and planned reservations offline.
Choose 2 to 8 parallel workers with `--workers`. Timing requires one
brief and one budget. See [Where did the spare slots go?](32-capacity.md).

## Watch the team change with the goal and budget

    python -m app.delegate
    python -m app.delegate --max-calls 5
    python -m app.delegate "Plan the introduction and contact" --json

The default portfolio brief creates five agents, including two grandchildren.
With five calls available, three agents handle the same brief. Offline mode
recognizes introduction, contact, project cards and keyboard navigation.
For other topics, [the live example](06-teams.md#one-live-run) lets the model
name its own roles. Live calls can incur charges. Both modes produce text only.

## Benchmark four strategies

    python -m app.benchmark
    python -m app.benchmark --case extra-step-F
    python -m app.benchmark --json

Compare a worker alone, self-review, independent review and independent review
with verification. The full offline run replays 60 first drafts for 240 paired
results. Inspect one case to see what feedback changed the answer.
The [benchmark results](05-benchmarks.md) separate scripted scores from the live sample.

## Compare verification with and without a critic

    python -m app compare
    python -m app compare --case never
    python -m app compare --json

Run five paths on the same 24 new hints. Inspect a single draft or see
paired gains, losses and extra rewrites for each verifier.
[When does a critic help?](31-review.md) explains the offline results.

## Review a draft and measure results

    python -m app.team --draft "Press J or K to jump."
    python -m app.evaluate

The offline critic flags the extra key and suggests a replacement. The writer
revises the hint and both reviewers check it again. The evaluation compares
critic decisions separately from the shared verifier's formatting rules.
Both commands work without credentials.

## Run the five-role team offline

    python -m app.team --key Space --action "move left" --max-chars 16

The planner requests a writer, a critic and an independent verifier. The coordinator creates them using the registry. The first draft omits the action. The revised hint fits exactly. Use --max-chars 1 to see an unresolved result (exit 1). Invalid arguments exit 2. Accepted runs exit 0.

## Try two different plans

    python -m app.team --plan examples/verify-first.json --max-calls 8
    python -m app.team --plan examples/cycle.json

The first plan lists the writer last. Dependencies put it first at execution time.
The second plan deliberately fails with exit 2 because its reviewers wait on each other.
The team reserves enough capacity for all proposed rounds before creating the writer.
The default cap is 20 agent calls. Use `python -m app.team --help` for the other limits.

See the [architecture notes](notes.md) for design decisions and the
[roadmap](roadmap.md) for planned work.

## Optional live mode

With an authorized OpenAI API key in the environment or the ignored `.env.local`,
this command sends the game hint task to OpenAI and may incur charges.

    python -m app.team --provider openai --max-revisions 0 --max-calls 5

The writer and critic each make one request. Planning, verification and
retry decisions stay local. [Read the cost controls](03-models.md) before enabling
revisions. API or local budget failures stop the run with exit 3. The optional
`python -m app.evaluate --live` compares two critic prompts on three cases and
can use six paid requests.
For one live four-strategy comparison, `python -m app.benchmark --live` generates
a new first draft, reuses identical work and permits at most six paid requests.

## Read the code in this order

1. Open agent.py, then demo.py. The worker forgets to say what J does.
2. Follow run() in orchestrator.py. Feedback goes back to the worker. Both the critic and the verifier must approve. The loop stops on success, an unchanged draft or the revision limit.
3. Open test_orchestrator.py. Find the case where the reviewer approves a broken hint. The independent check catches the missing key.

The demo roles are scripted for this one task. They illustrate control flow and cannot understand arbitrary goals. An accepted result only means the configured checks passed.

## Try a failing hint

Change the revised hint to "Press K to jump." Predict the outcome, run the demo and inspect the failed check. Restore J. Add a test for a hint exactly 45 characters long.
