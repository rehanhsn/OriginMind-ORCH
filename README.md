# OriginMind-ORCH

Project First is a Python experiment in how agents divide work, review answers and verify results. It runs offline by default.

- [Phase 1 · Build a reusable Agent](PHASE_1.md) follows a draft through two rounds of review.
- [Phase 2 · Validate a plan before running it](PHASE_2.md) follows dependencies, rejects cycles and counts calls.
- [Phase 3 · Connect a real writer and critic](PHASE_3.md) traces a live GPT-6 Luna run, including token usage and cost.
- [Phase 4 · Check the critic's evidence](PHASE_4.md) follows a correction and compares two critics against labeled examples.
- [Phase 5 · Compare four strategies](PHASE_5.md) measures how often review helps, how much work it adds and when verification matters.
- [Phase 6 · Let agents choose their own specialists](PHASE_6.md) follows a project brief down a tree of assignments and back up as a combined answer.
- [Phase 7 · Run independent agents in parallel](PHASE_7.md) compares elapsed time, shared limits and ordered results.
- [Phase 8 · Share project memory and artifacts](PHASE_8.md) tracks a contribution across different teams and project revisions.
- [Phase 9 · Verify integration and resolve conflicts](PHASE_9.md) compares API and database proposals, assigns corrections and checks the combined result.
- [Phase 10 · Execute integration tests and repair failures](PHASE_10.md) runs a client against a local HTTP API and SQLite, then retests targeted fixes.
- [Phase 11 · Generate and verify a Python repair](PHASE_11.md) gives a code writer failure evidence and tests each proposed client function in a temporary directory.

Run from this folder with Python 3.10+ and no external packages.

    python demo.py
    python -m unittest -v

## Repair the client extractor

    python integrate.py --repair-code offline --project extractor-lab
    python integrate.py --project extractor-lab --id-field member_key
    python workspace.py extractor-lab --version 1 --json

The offline writer supplies a scripted fix. The second run reuses the saved
Python function against a different ID field. The [Phase 11 guide](PHASE_11.md)
explains the restricted source format, rollback and optional paid OpenAI mode.

## Watch a passing contract fail during execution

    python integrate.py --execute --max-repairs 0
    python integrate.py --execute
    python integrate.py --execute --project users-lab --json

The first run deliberately exits 1. The second repairs two settings and
repeats all six checks. The third stores the evidence and working settings
in a named project. These commands use a temporary loopback HTTP server,
synthetic user IDs and an in-memory SQLite database. No API key is needed.

## Catch a disagreement between specialists

    python integrate.py
    python integrate.py --spec examples/ambiguous.json
    python integrate.py --spec examples/ambiguous.json --id-field user_id

The first command corrects three interface fields. The second deliberately
stops with exit 1 because the ID naming rule is missing. The third supplies
the decision and verifies the correction. Use `--project users` to save a
verified revision. This offline example checks structured proposals only.

## Reuse a specialist's work in a later run

    python delegate.py --project portfolio --audience recruiters --workers 2
    python delegate.py --project portfolio "Plan the introduction and contact"
    python workspace.py portfolio --history
    python workspace.py portfolio --version 1

Watch the copywriter reuse the content designer's introduction. Named projects
save goals and answers locally in plain text inside an ignored SQLite database.
Without `--project`, runs remain independent. [Read the workspace guide](PHASE_8.md)
for audience changes, individual artifacts, conflicts and optional live use.

## Compare sequential and parallel work

    python delegate.py --workers 1 --delay-ms 100
    python delegate.py --workers 2 --delay-ms 100

Both commands run offline. Each call simulates 100 ms of waiting. Compare
the elapsed time and peak active calls printed below the tree. One worker
is the default. Remove the delay to run without simulated waiting.

## Watch the team change with the goal and budget

    python delegate.py
    python delegate.py --max-calls 5
    python delegate.py "Plan the introduction and contact" --json

The default portfolio brief creates five agents, including two grandchildren.
With five calls available, three agents handle the same brief. Offline mode
recognizes introduction, contact, project cards and keyboard navigation.
For other topics, [the live example](PHASE_6.md#one-live-run) lets the model
name its own roles. Live calls can incur charges. Both modes produce text only.

## Benchmark four strategies

    python benchmark.py
    python benchmark.py --case extra-step-F
    python benchmark.py --json

Compare a worker alone, self-review, independent review and independent review
with verification. The full offline run replays 60 first drafts for 240 paired
results. Inspect one case to see what feedback changed the answer.
The [Phase 5 results](PHASE_5.md) separate scripted scores from the live sample.

## Review a draft and measure results

    python team.py --draft "Press J or K to jump."
    python evaluate.py

The offline critic flags the extra key and suggests a replacement. The writer
revises the hint and both reviewers check it again. The evaluation compares
critic decisions separately from the shared verifier's formatting rules.
Both commands work without credentials.

## Run the five-role team offline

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

## Optional live mode

With an authorized OpenAI API key in the environment or the ignored `.env.local`,
this command sends the game hint task to OpenAI and may incur charges.

    python team.py --provider openai --max-revisions 0 --max-calls 5

The writer and critic each make one request. Planning, verification and
retry decisions stay local. [Read the cost controls](PHASE_3.md) before enabling
revisions. API or local budget failures stop the run with exit 3. The optional
`python evaluate.py --live` compares two critic prompts on three cases and
can use six paid requests.
For one live four-strategy comparison, `python benchmark.py --live` generates
a new first draft, reuses identical work and permits at most six paid requests.

## Read the code in this order

1. Open agent.py, then demo.py. The worker forgets to say what J does.
2. Follow run() in orchestrator.py. Feedback goes back to the worker. Both the critic and the verifier must approve. The loop stops on success, an unchanged draft or the revision limit.
3. Open test_orchestrator.py. Find the case where the reviewer approves a broken hint. The independent check catches the missing key.

The demo roles are scripted for this one task. They illustrate control flow and cannot understand arbitrary goals. An accepted result only means the configured checks passed.

## Your first exercise

Change the revised hint to "Press K to jump." Predict the outcome, run the demo and inspect the failed check. Restore J. Add a test for a hint exactly 45 characters long.

## Next milestones

- Test whether a planner can choose the least expensive strategy that satisfies each task.
- Expand beyond the three required steps once we can measure how different teams perform.
- Expose the recorded attempts through FastAPI and display them in a React timeline.

Keep credentials outside Git. Review staged changes with git diff --cached before committing.
<hr />
<h2>PHASE 1</h2>
# Phase 1 | Build a reusable Agent

**Goal**: explain how two instances of one Python class can do different jobs.
The demo runs offline. All decisions are scripted. No model, keys or packages are needed.

## 1. Run the example

From this repository in the VS Code terminal, run these commands.

    python demo.py
    python -m unittest -v

The writer tries "Press J." The verifier finds the key and accepts the length.
The critic sees no action word and requests a revision. "Press J to jump." passes both.
Expect two calls per agent. Each run of the demo creates fresh objects.

## 2. Read [agent.py](agent.py) line by line

| Python | What happens |
| --- | --- |
| class Agent | Define a type. Two objects can share this definition and hold separate data. |
| def __init__(self, role, action) | Python calls this initializer when you create an instance. The parameter self refers to that instance. |
| if not isinstance(role, str) or not role.strip() | Reject non-text roles and names containing only whitespace. |
| raise ValueError | Stop construction and explain what is missing. |
| if not callable(action) | Check whether Python can call the supplied object. This check cannot guarantee the right number of arguments. |
| raise TypeError | Reject something like the string "worker" in place of a function. |
| self.role = role.strip() | Store the cleaned label for display. A label alone has no effect on behavior. |
| self.action = action | Save a function for later. Parentheses here would call it immediately. |
| self.calls = 0 | Give this instance its own starting count. |
| def run(self, goal, *inputs) | Define a method. The star collects the remaining arguments into a tuple. |
| if not isinstance(goal, str) or not goal.strip() | Validate the goal before counting an attempt. |
| raise ValueError | A blank goal stops here. |
| self.calls += 1 | Count one attempted action, even if the action itself later raises an error. |
| return self.action(goal, *inputs) | The star now unpacks the tuple, passing separate arguments. Send the action's result back to the caller. |

The str annotations document expected inputs. The explicit checks enforce them.

## 3. Follow the first draft in [demo.py](demo.py)

    writer = Agent("Hint writer", worker)
    reviewer = Agent("Clarity critic", critic)

This is composition. Each object receives the function that does its job.
When you pass writer.run to the orchestrator, Python remembers which object owns the method.
Only the loop decides when to call it.

| Call | What the action receives | Return value |
| --- | --- | --- |
| writer.run(GOAL, "", ()) | Goal, empty previous draft, empty feedback | "Press J." |
| reviewer.run(GOAL, "Press J.") | Goal and draft | A tuple containing one suggestion |
| verify(GOAL, "Press J.") | Goal and draft | An empty tuple indicating no failures |

The comma in ("fix this",) creates a one-item tuple. In [orchestrator.py](orchestrator.py),
the loop joins the critic's suggestions and verifier failures into one tuple for the writer.
This worker only checks whether feedback exists. It cannot interpret arbitrary instructions.

## 4. Try a change without modifying any files

Run python in the terminal, then paste this snippet into the Python prompt.

```python
from demo import GOAL, make_team, verify
from agent import Agent
from orchestrator import run

def better_hint(goal, previous, feedback):
    return "Press J to jump."

writer = Agent("New writer", better_hint)
_, reviewer = make_team()
history = run(GOAL, writer.run, reviewer.run, verify)
print(history[-1].accepted, writer.calls, reviewer.calls)
```

Predict the three values before pressing Enter. Expect True 1 1.
Now change J to K in the function and repeat the snippet with fresh agents.
Expect False 2 2. The reviewer accepts the action word, but the verifier rejects the key.
The second identical answer triggers the loop's stop condition. Type exit() to leave Python.

## 5. Check your understanding

- If you rename "New writer" to "Expert", will the output improve? Explain why.
- Which object owns the call count? Where is the revision limit enforced?
- Find the replacement-writer example in [test_agent.py](test_agent.py). Add a test where the writer returns the wrong key twice. Assert that the run stops and the last attempt fails.

## 6. Follow the five-role team

Run python team.py and open [team.py](team.py). Task stores the key, action, character limit and revision limit in one immutable object. Its goal property turns those fields into a sentence. Try changing them through the command line.

- In [agent.py](agent.py), each instance has a unique ID and optional parent ID. A run moves from ready to running to completed or failed. Failed agents can retry. Re-entering a running agent raises an error.
- In [registry.py](registry.py), get finds one agent by ID and children lists direct reports. A parent must already exist. The default limits are eight agents, three children per agent and depth three with a root at zero.
- AgentFactory maps trusted role names to functions. The role list in plan is scripted. Each execution creates a fresh registry.
- In [test_team.py](test_team.py), follow test_state_and_retry and test_impossible_length. The first checks whether code ran successfully. The second checks whether its output satisfied the user.
