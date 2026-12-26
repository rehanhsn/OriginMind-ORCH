# Before the first call

The planner proposes an execution order. The coordinator decides whether the plan fits the budget. Follow one run from a JSON proposal to a verified hint.
Everything here runs locally with Python 3.10+ and the standard library.

## Start with a plan that looks backwards

    python -m app.team --plan examples/verify-first.json --max-calls 8

Open [the proposal](../examples/verify-first.json). Its first row asks for a review.
Its last row asks for a draft. Running the list from top to bottom would give
the critic an empty desk. The key to reading each row is **depends_on**.

| Step ID | Agent | What needs to finish first? | Depth |
| --- | --- | --- | --- |
| draft | Writer | Nothing | 0 |
| check | Verifier | draft | 1 |
| review | Critic | draft and check | 2 |

The terminal prints `Writer -> Verifier -> Critic`. This ordering is called a
**topological sort**. Every prerequisite comes before its dependent step.
The graph is directed because the arrows have a direction. It is acyclic
because following those arrows never leads back to the same step. Together
these properties give us a directed acyclic graph, or DAG.

In the default plan, both reviewers depend only on the draft. Either can go
first. The program still runs them one at a time. In both plans, the critic
gets the goal and draft, and the verifier keeps its own findings separate.
A dependency can control timing without granting access to another review.

## Follow the code

| Where to look | What happens in this run |
| --- | --- |
| [team.py](../app/team.py), `coordinate` | The coordinator calls the planner with the goal and the user's revision ceiling. The file supplies the planner's reply. |
| [planning.py](../app/planning.py), `validate_plan` | It checks the proposal fields. The file requests one revision, within the default ceiling of two. |
| `_parse_steps` | It requires three distinct IDs and exactly one of each approved role. It copies dependencies to tuples so changes to the input list cannot rewrite the accepted plan. |
| `_ordered_steps` | It rejects missing references, sorts the graph, checks that both reviewers depend on the writer and measures the longest dependency path. |
| `Plan.required_calls` | It calculates the maximum cost in agent calls. If the plan fits, the coordinator creates the three agents. |
| [team.py](../app/team.py), `run_round` | The writer creates a draft. Each reviewer sees that same draft. Their two results are saved separately in an `Attempt`. |
| [orchestrator.py](../app/orchestrator.py), `run_rounds` | It keeps the attempt, checks acceptance and stalls, and passes feedback to the writer if another round is allowed. |

The execution order and the reporting hierarchy answer different questions.
The verifier can run before the critic and still report to the coordinator.
The [registry](../app/registry.py) limits the depth of that hierarchy separately.

## Count the calls

The coordinator and planner use two setup calls. Each round costs three more.
The first draft also needs both reviews, even if no revisions are allowed.

    maximum calls = 2 + 3 × (1 + proposed revisions)

| Proposed revisions | Maximum calls | What the default writer does |
| --- | --- | --- |
| 0 | 5 | Stops after the incomplete first hint |
| 1 | 8 | Fixes the hint on its second try |
| 2 | 11 | Succeeds after 8 calls and leaves 3 unused |

For the example, the first draft is `Press J.` The verifier finds the right key
and length. The critic asks for the missing action. The second draft is
`Press J to jump.` Both checks pass. You should see `Agent calls used: 8/8`.

The user sets the limits. The planner can request fewer revisions. It cannot
raise the ceiling or set its own call budget. Before the writer starts, the
team checks the worst case. During execution, `invoke` also sums each agent's
call counter before allowing another call. These counts include local Python
functions. Token usage, elapsed time and money require separate measurements.

## See why a run stops

Run each command from the repository root. The last three intentionally fail
validation, before the team creates a writer, critic or verifier.

| Command | Expected outcome | Exit |
| --- | --- | --- |
| `python -m app.team --max-calls 11` | Accepted after 8 calls | 0 |
| `python -m app.team --max-revisions 0 --max-calls 5` | Valid plan, unresolved hint | 1 |
| `python -m app.team --max-calls 10` | The default two revisions could need 11 calls | 2 |
| `python -m app.team --plan examples/verify-first.json --max-depth 1` | The longest path has two edges | 2 |
| `python -m app.team --plan examples/cycle.json` | Each reviewer is waiting for the other | 2 |

A revision repeats a **finished round** under the orchestrator's control.
A cycle inside the round can prevent it from ever finishing. This is why
the orchestrator owns retries and the graph describes a single round.

## How a future model fits in

The default `offline_planner(goal, max_revisions)` returns a Python dictionary.
A future adapter can send those inputs to a model, decode its JSON response
and return the same kind of dictionary. The coordinator still validates
that data. Only trusted local code supplies functions to the agent factory.

Run `python -m unittest -v` to see the checks. In [test_planning.py](../tests/test_planning.py),
`test_actual_calls_follow_dependencies_and_isolate_reviews` records the actual
calls and their inputs. `test_rejection_before_creating_workers` records which
agents existed when a bad plan was rejected.

Why does `test_every_three_step_graph` check 512 graphs? Each step can name
any of three IDs, including itself. That gives nine possible arrows. Each
arrow is present or absent, giving 2⁹ = 512 combinations. Only three pass
the current rules. Both reviewers need the draft, and at most one reviewer
can wait for the other.

The tests establish execution behavior. The hint rules still rely on text
patterns and can accept contradictory sentences such as
`Press J to crouch, not to jump.` Keep that case for future quality evaluations.

---

[Field Guide](README.md) | [Next → One model, two roles](03-models.md)
