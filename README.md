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
