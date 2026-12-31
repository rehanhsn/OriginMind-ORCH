# Who should check a hint the team has never seen?

The player should use F1 to show or hide a map. The draft says
“Tap F1 twice to show or hide map.” Which word should make us pause?

Run this from the v0.4.0 repository root. With a [local build](28-package.md#install-a-local-build)
installed, replace `python -m app` with `python -m originmind`.

    python -m app unseen --case map-repeat

## Follow the decision

1. **Read the request.** The hint contains F1 and the whole action. It fits
   the length limit. The word “or” belongs to “show or hide map.”
2. **Find comparable drafts.** There is no conflict in the instruction
   itself that the scripted critic recognizes. The wording falls outside
   the two standard formats, so the router looks up “other wording.”
3. **Compare the evidence.** In that group the worker, self-reviewer and
   critic each delivered six correct hints out of nine. Adding the exact
   check delivered all nine. Those are training counts, not odds for F1.
4. **Check the budget.** The winning route needs room for five steps.
   With three available, the router stops before running an agent.
5. **Run the chosen route.** The critic misses “twice.” The verifier
   rejects the format, the writer revises the hint and the verifier checks
   it again. The result is “Press F1 to show or hide map.”

The verifier only accepts two formats. It catches this mistake without
understanding how many keypresses the game requires.

## What would change the decision?

Keep the task fixed. Run the following command with each draft in the table.

    python -m app run --key F1 --action "show or hide map" --draft "Tap F1 twice to show or hide map." --max-chars 48 --trace

| Draft | Signal | Strategy | Step limit needed |
| --- | --- | --- | ---: |
| Press F1 to show or hide map. | Standard format | A · Worker | 1 |
| Show or hide map with a shortcut. | Missing F1 | B · Self-review | 3 |
| Maybe press F1 to show or hide map. | “Maybe” makes the instruction uncertain | C · Critic | 3 |
| Tap F1 twice to show or hide map. | Unfamiliar instruction | D · Critic and verifier | 5 |

The training profile ranks the four strategies by correct deliveries in the group.
Ties go to the smallest worst-case step count, then A through D in order.
The router also checks for [supported paraphrases](34-wording.md) that
the worker can keep unchanged.
The router stops if nobody succeeded or the chosen route exceeds the budget.

Use `--plan` instead of `--trace` to see the decision without running it.
A trace includes the steps taken and the actual feedback. A delivered
answer can still be wrong. A personal draft has no hidden answer label.

## How do we keep the comparison fair?

    python -m app unseen
    python -m app unseen --max-steps 3
    python -m app unseen --json

The [original experiment](12-routing.md) changes keys while keeping the
sentence patterns. This experiment fits the same 36 training drafts from
F, G and H in memory. It ignores saved profile overrides and writes nothing.
The router sees only the task, draft, step budget and training counts.

Eight new goals each have one familiar draft and three unfamiliar ones.
The tests replace the key and action with placeholders to check for repeated
wording. The 24 new patterns are distinct from the training patterns.
These are 32 drafts for eight goals, not 32 independent tasks.

The evaluator records each decision **before** running the affordable
alternatives on that same draft. It uses the selected outcome for the
routed score. Only the evaluator reads the hand-written labels, which
accept several correct paraphrases. Every strategy gets at most one rewrite.

| Strategy | Correct out of 32 | Steps | Correct on 24 new patterns | Steps on new patterns |
| --- | ---: | ---: | ---: | ---: |
| Worker | 16 | 32 | 8 | 24 |
| Self-review | 21 | 70 | 13 | 54 |
| Critic | 29 | 80 | 21 | 64 |
| Critic and verifier | 32 | 144 | 24 | 120 |
| Profile alone | 32 | 106 | 24 | 98 |
| Router | 32 | 76 | 24 | 68 |

The router chose A sixteen times, B five times, C five times and D six
times. It saved 68 steps compared with always using D. The eight familiar
drafts account for 16 of those savings. Steps count workflow operations,
excluding fitting, routing and grading. They do not measure elapsed time,
tokens or money.

With a three-step limit, 26 routed drafts succeeded and six were blocked.
The profile alone delivered 19 and blocked 13.
The critic alone delivered 29 correct and three wrong answers. The router
prioritizes preserving checks, even when that means fewer deliveries.
A blocked route never starts. A withheld answer failed a final check.

## When was the extra work unnecessary?

    python -m app unseen --case map-once

“Press F1 once to show or hide map.” is already correct. The profile
alone would spend five steps. The router recognizes “once” and keeps
the draft in one step. Across all correct routes, the team used six
more steps than the cheapest correct choices in hindsight. The answer
labels needed to make those choices are unavailable during a real run.

These examples are scripted regression tests. They show how the rules
behave on these drafts. They cannot establish how a live model will
perform or whether the same policy works in a different domain.

## What if the task is a project?

    python -m app run "Plan a student portfolio with contact, project cards and keyboard navigation" --workers 1 --plan
    python -m app run "Review the API contract" --plan

Try the first command with three workers and then with `--max-calls 3`.
The team moves from sequential work to parallel assignments to one agent.
The second command selects a contract check. Existing project evidence
can require additional checks. Unknown or mixed requests stop. These
decisions use separate rules and are outside the hint scores.

[Router](../app/routing.py) · [Drafts](../app/unseen_cases.py) · [Experiment](../app/unseen.py) · [Tests](../tests/test_unseen.py)

---

[Previous ← Where did the spare slots go?](32-capacity.md) | [Field Guide](README.md) | [Next → When should a writer leave a hint alone?](34-wording.md)
