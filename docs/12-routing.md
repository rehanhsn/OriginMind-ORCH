# How much review is enough?

Run these from the repository root. The router works offline. It recognizes
three task families and uses different evidence for each.

| Input | Evidence | Decision |
| --- | --- | --- |
| A control hint | Draft features and benchmark results | How much review to use |
| A portfolio brief | Prior work, audience, topics and limits | Reuse, work alone or delegate |
| A user API goal | Requested outcome and saved checks | Verify, execute or repair |

## Watch the decision change

    python -m app.route --draft "J: jump"
    python -m app.route --draft "Press J."
    python -m app.route --draft "Do not press J to jump."
    python -m app.route --draft "Press J twice to jump." --plan

The default task is to explain how to jump using J. Use `--key`, `--action`
and `--max-chars` to change it. The first hint matches an accepted format.
The second omits the action. The third contains a contradiction. The fourth
adds an extra step that a critic can miss. Remove `--plan` to run the fourth
example and see the corrected answer.

| Draft group | Worker A | Self-review B | Critic C | Critic + checks D | Pick |
| --- | ---: | ---: | ---: | ---: | --- |
| Standard | 6/6 | 6/6 | 6/6 | 6/6 | A |
| Literal gap | 0/12 | 12/12 | 12/12 | 12/12 | B |
| Conflicting language | 0/9 | 0/9 | 9/9 | 9/9 | C |
| Other wording | 6/9 | 6/9 | 6/9 | 9/9 | D |

These are successes on the **36 examples used to fit the router**.
[The selector](../app/routing.py) checks the groups in table order. A
missing key, missing action or excessive length counts as a literal gap.
The selector takes the highest success count in that group, then the lowest
worst-case step count. A remaining tie uses A, B, C, D order. That last
rule explains why self-review wins the tie with the critic on literal gaps.
If every strategy scored zero, the router stops. For a conflict, the
router looks for warnings in the instruction. A word like “or” in the
requested ending “to show or hide map” belongs to the action.

The table describes the original profile. The current router also
[recognizes complete one-key instructions](34-wording.md). When a
supported paraphrase fits the limit, the worker keeps it unchanged.

One step is the starting contribution, a review, a format check, a rewrite
or a recheck. The ceilings are 1, 3, 3 and 5 respectively. If the winner
exceeds `--max-steps`, routing stops before executing a weaker workflow.
Try the fourth example with `--max-steps 3`. Only the selected strategy
runs during normal use.

## Check the numbers yourself

    python -m app.routing_eval

[The evaluation](../app/routing_eval.py) fits on keys F, G and H. It then
compares all four strategies and the router on the 24 examples for P and V.
The router sees the task and draft. The evaluator reads the answer labels.

| Strategy | Correct deliveries | Workflow steps |
| --- | ---: | ---: |
| Worker | 8/24 | 24 |
| Self-review | 16/24 | 56 |
| Critic | 22/24 | 64 |
| Critic + checks | 24/24 | 112 |
| Profile alone | 24/24 | 76 |
| Routed | 24/24 | 60 |

The router chose A eight times, B eight times, C six times and D twice.
It used 52 fewer steps than always using D, about 46%. Routing and grading
overhead are excluded. The training and evaluation examples share wording
patterns. This comparison cannot predict performance on new task families,
elapsed time or API costs. The [profile](../app/routing_profile.json) is
fixed between explicit refreshes. The router does not learn from personal data.

What happens when the wording changes too? Run `python -m app unseen`
from the current checkout to [try eight new goals](33-unseen.md).

## Choose the team size

    python -m app.route "Plan introduction and contact" --max-calls 3
    python -m app.route "Plan introduction and contact" --workers 1
    python -m app.route "Plan introduction and contact" --project portfolio --audience classmates
    python -m app.route "Plan introduction and contact" --project portfolio

The first run uses one agent. Delegating two assignments needs four calls
including the coordinator's decision and synthesis. The second runs the
specialists sequentially. With a fresh project, the third permits parallel
work. The fourth returns the saved offline answer with zero new calls and
no duplicate revision. Change the audience to `recruiters` to force new work.

Use `Plan` followed by introduction, contact, project cards or keyboard
navigation. Reuse requires the latest offline goal to match after ignoring
case and whitespace, with the same audience. Parallel scheduling permits
overlap but cannot guarantee a speedup.

## Preserve earlier project guarantees

    python -m app.route "Verify API contract" --project users
    python -m app.route "Test API" --project users
    python -m app.route "Repair client extractor" --project users
    python -m app.route "Verify API contract" --project users --plan

The first request checks a structured contract. The second adds loopback
HTTP and SQLite tests. The third adds the restricted offline code writer.
The final preview shows that the saved extractor also needs verification.
The router replays existing code without requesting a new proposal. With
`--static-only` it stops if a required check would involve execution.

[The entry point](../app/route.py) accepts `--spec` for the API contract.
Unknown or mixed requests stop with exit 2. A preview selects a workflow
without running it or validating the contents of the spec. The existing
workflow handles validation, unresolved results and publication.

Run `python -m unittest -v tests.test_routing` for the routing tests,
including parity checks against all 240 benchmark outcomes.

---

[Field Guide](README.md) | [Next → What has to happen first?](13-plans.md)
