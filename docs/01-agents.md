# One draft, two agents

A writer and a reviewer share the same Agent class. Their actions give them different jobs.
The demo runs offline. All decisions are scripted. No model, keys or packages are needed.

## Run the example

Run both commands from the repository root.

    python -m app.demo
    python -m unittest -v

The writer tries "Press J." The verifier finds the key and accepts the length.
The critic sees no action word and requests a revision. "Press J to jump." passes both.
Expect two calls per agent. Each run of the demo creates fresh objects.

## Read [agent.py](../app/agent.py) line by line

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

## Follow the first draft in [demo.py](../app/demo.py)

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

The comma in ("fix this",) creates a one-item tuple. In [orchestrator.py](../app/orchestrator.py),
the loop joins the critic's suggestions and verifier failures into one tuple for the writer.
This worker only checks whether feedback exists. It cannot interpret arbitrary instructions.

## Try a change without modifying any files

Run python in the terminal, then paste this snippet into the Python prompt.

```python
from app.demo import GOAL, make_team, verify
from app.agent import Agent
from app.orchestrator import run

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

## Try a different reviewer

- If you rename "New writer" to "Expert", will the output improve? Explain why.
- Which object owns the call count? Where is the revision limit enforced?
- Find the replacement-writer example in [test_agent.py](../tests/test_agent.py). Add a test where the writer returns the wrong key twice. Assert that the run stops and the last attempt fails.

## Follow the five-role team

Run python -m app.team and open [team.py](../app/team.py). Task stores the key, action, character limit and revision limit in one immutable object. Its goal property turns those fields into a sentence. Try changing them through the command line.

- In [agent.py](../app/agent.py), each instance has a unique ID and optional parent ID. A run moves from ready to running to completed or failed. Failed agents can retry. Re-entering a running agent raises an error.
- In [registry.py](../app/registry.py), get finds one agent by ID and children lists direct reports. A parent must already exist. The default limits are eight agents, three children per agent and depth three with a root at zero.
- AgentFactory maps trusted role names to functions. The role list in plan is scripted. Each execution creates a fresh registry.
- In [test_team.py](../tests/test_team.py), follow test_state_and_retry and test_impossible_length. The first checks whether code ran successfully. The second checks whether its output satisfied the user.

---

[Field Guide](README.md) | [Next → Before the first call](02-planning.md)
