# Who joins the team?

The [hint benchmark](05-benchmarks.md) compares four fixed teams. In the portfolio
planner, each agent can request specialists as it discovers smaller assignments.

## Watch one decision change the team

Run these from the repository root with Python 3.10 or newer. Both are free.

    python -m app.delegate
    python -m app.delegate --max-calls 5

The first command asks for a student portfolio with an introduction, project
cards and keyboard navigation. Read the assignments from top to bottom.

    Coordinator                                 2 calls
    ├── Content designer                        1 call
    └── Interface designer                      2 calls
        ├── Layout designer                     1 call
        └── Accessibility reviewer              1 call

The coordinator requests **two** agents. The interface designer receives
the cards and navigation assignment and makes its own decision to split it.
The layout designer recommends a title, a contribution and a demo link per
card. The accessibility reviewer suggests tabbing through links in reading
order and checking visible focus. The interface designer combines those
notes. The coordinator then adds the content designer's introduction advice.

Each line shows how many children the agent requested out of the maximum
allowed at that moment. A value of `0/3` means the agent could have asked
for help and chose to work alone. A value of `0/0` means it had to work alone.

| Same goal | Agents | Calls used | What the interface designer does |
| --- | ---: | ---: | --- |
| Default, 12 calls available | 5 | 7 | Requests two specialists and combines their notes |
| 5 calls available | 3 | 4 | Handles both topics directly |
| `--max-depth 0` | 1 | 1 | The coordinator handles all topics itself |

The offline provider uses [four topic rules](../app/delegate.py) and joins prepared
recommendations. This makes the results repeatable. Try changing the goal.

    python -m app.delegate "Plan an introduction"
    python -m app.delegate "Plan an introduction and contact"
    python -m app.delegate "Plan project cards and keyboard navigation" --json

The first needs one agent. The second adds a copywriter and a contact editor.
The third adds a layout designer and an accessibility reviewer. Only the four
listed topic phrases drive offline decisions. Other requirements can be missed.

## Follow a request through the code

1. **Decide.** In [delegate.py](../app/delegate.py), either `offline` or
   `OpenAIDelegate.decide` receives a role, an objective, a child allowance
   and initially empty reports. It can return an answer with no children or
   a proposal like the one below.
2. **Validate.** [delegation.py](../app/delegation.py) checks every proposed role and
   objective before creating the first sibling. It rejects extra fields, mixed
   answers and requests, and repeated sibling or ancestor objectives after
   normalizing spaces and case. Paraphrases can slip through, so hard limits
   still apply.
3. **Create.** [AgentFactory](../app/registry.py) uses the trusted `contribute` action.
   The generated role is a label. Python sets the parent ID and registers all
   siblings before any of them starts. Every [Agent](../app/agent.py) has its own ID
   and call count. No role can grant itself shell, file or tool access.
4. **Return.** The same decision process runs for each child in order. A parent
   gets just its direct children's roles, objectives and answers. Its second
   call must produce the combined answer. Each child assignment needs enough
   context to stand alone because children do not receive the full conversation.

```json
{
  "answer": "",
  "children": [
    {"role": "Layout designer", "objective": "Plan the portfolio project cards."},
    {"role": "Accessibility reviewer", "objective": "Plan the portfolio keyboard navigation."}
  ]
}
```

## Why a five-call budget leaves one call unused

Reserve one call for the coordinator to decide. Two children require two
more calls plus one for the coordinator to combine their answers. That
commits four calls. Even adding **one** grandchild would require two more
calls, one for the grandchild and one for its parent to synthesize. The
remaining call cannot cover both. The engine tells the interface designer
it has zero child slots before it decides.

| Option | Default | Allowed range |
| --- | ---: | --- |
| `--max-agents` including the root | 8 | 1–32 |
| `--max-children` per parent | 3 | 0–3 |
| `--max-depth` with root at zero | 3 | 0–8 |
| `--max-calls` for the whole tree | 12 | 1–64 offline, capped at 6 live |

## One live run

This optional command sends the brief, generated assignments and contributions
to OpenAI. Use your own authorized credential as described in
[the model guide](03-models.md). It can incur charges.

    python -m app.delegate --provider openai --max-calls 4 --json "Plan a student portfolio homepage. Delegate the opening introduction and keyboard navigation to two specialists of your choice. Combine their advice into a short brief."

The prompt specified the two tasks and the number of specialists. GPT-6 Luna chose
the titles and wrote the narrower objectives. Each specialist ran in a
separate request using the same model.

| Request | Role | Contribution |
| --- | --- | --- |
| 1 | Coordinator | Proposed the two assignments |
| 2 | Introduction Copy Specialist | Wrote a greeting with placeholders for the student's name, school and interests |
| 3 | Keyboard Navigation Specialist | Recommended a skip link, logical tab order and visible focus |
| 4 | Coordinator | Combined the greeting and navigation advice into one brief |

The local meter recorded **1,092 input tokens, 379 output tokens and an
estimated $0.0002987** for this run. Future runs can differ. The same
[usage ledger](../app/usage.py) and [request size checks](../app/models.py) apply across
the tree. The JSON includes `actual_usage` on a successful live run. The
meter also prints to standard error so standard output remains valid JSON.

This sample exercises one level of live delegation. The deeper tree above
was tested offline. To let the model choose the size of the team too, give
it a goal without a team size. It can answer on its own.

## What counts as success?

Exit 0 means a complete text brief was returned. Reviewers can offer
advice but cannot veto publication. No independent check confirms that the final brief
satisfies every requirement. This demo does not build or test a website.
Exit 2 means invalid input or a rejected decision. Exit 3 means a provider,
request size, ledger or spending error. A failed child stops the run.
Earlier live requests may already have incurred charges.

Run `python -m unittest -v tests.test_delegation` to inspect the offline tests,
including a provider that always asks for as many children as possible.
Run `python -m app.benchmark` to reproduce the four-strategy comparison.

---

[Field Guide](README.md) | [Next → The critical path](07-parallel.md)
