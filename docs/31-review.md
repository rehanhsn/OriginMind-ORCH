# When does a critic help?

A hint says “Never press U to unlock gate.” The key is U. The action is
“unlock gate”. The length fits. A check for those three requirements
passes an instruction that tells the player to do the opposite.

Try it from the repository root.

    python -m app compare --case never
    python -m app compare
    python -m app compare --json

With OriginMind v0.3.0 or newer installed, use `originmind compare` instead.
The experiment runs offline without a key. Use `--help` to list the cases.

## Change one thing at a time

[The original benchmark](05-benchmarks.md) adds verification to an
independent critic. Here we reverse the question. Given a verifier, what
changes if we add a critic?

Each of 24 new goals has one fixed draft. Eight start correct and sixteen
have deliberate faults. The keys, actions and goals are separate from the
original 60 cases and from the router's training and evaluation sets.
These are hand-written probes in the same hint domain. We chose the mix
to expose mistakes, so it cannot tell us how common they are in use.

| Path | First decision | After a rewrite |
| --- | --- | --- |
| `verify` | Require the key, length and one of two exact formats. | Repeat the exact check. |
| `critic` | Look for confused keys, actions, contradictions, ambiguity and length. | Deliver the writer's revision directly. |
| `verify+critic` | Ask for a rewrite if either finds a problem. | Repeat the exact check. |
| `literal` | Check only the key, action phrase and length. | Repeat the literal check. |
| `literal+critic` | Ask for a rewrite if either finds a problem. | Repeat the literal check. |

The last two rows reuse the scripted author's literal checks as a
deliberately limited verifier. The original self-review strategy does
not recheck its rewrite. Here both verifiers can block delivery.

All paths get the same task, draft and allowance of one rewrite. The
critic sees the task and draft without the verifier's feedback or the
answer label. The same scripted writer picks an alternative that fits.
It reacts to the request to revise and ignores the wording of suggestions.
This measures the decision to rewrite. It does not measure coaching quality.

## Read the results side by side

| Path | Successful deliveries | Bad deliveries | Reviews | Checks | Rewrites | Rewrites of correct drafts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exact verification | 24/24 | 0 | 0 | 44 | 20 | 4 |
| Critic alone | 20/24 | 4 | 24 | 0 | 15 | 3 |
| Exact verification with critic | 24/24 | 0 | 24 | 46 | 22 | 6 |
| Literal verification | 12/24 | 12 | 0 | 28 | 4 | 0 |
| Literal verification with critic | 20/24 | 4 | 24 | 39 | 15 | 3 |

A successful answer must be delivered and pass the separate
[meaning rubric](../app/benchmark_cases.py). The evaluator uses the fixed
label for an unchanged draft and a small set of accepted wordings for new
answers. Valid paraphrases can still fail exact formatting. A withheld
answer counts as a miss. None were withheld in this run.

- **Exact checks** tied on all 24 tasks. Run `--case use-item`. In “Press M
  to use medkit.” the critic mistakes “use medkit” for another command.
  The rewrite is still correct. This and `two-verbs` cost two extra
  rewrites and two extra checks, on top of 24 reviews.
- **Literal checks** gained eight successes with review, lost none and
  tied on sixteen. The critic requested eleven additional rewrites. Three
  changed already correct answers. Run `--case never` for a gain.
- **Shared misses** include `triple`, `modifier`, `delay` and `hold`.
  “Press O for five seconds to open hatch.” adds an unsupported delay.
  The critic and literal checks accept it. Exact verification rejects it.

In JSON, `cases` records what each path saw, why it revised and whether
it delivered. `adding_critic` lists gains and losses by case so an
improvement cannot hide a regression on another task. A tie means both
succeeded or both missed. The work columns count operations. They do not
predict latency or price.

The exact verifier and writer share two templates. That gives verification
a strong advantage here. When a rule covers the whole answer, measure
whether a reviewer changes any outcomes before paying for it. When a rule
checks only parts of the answer, look at the mistakes that still get
through. Neither result establishes how a live model will perform.

[Comparison source](../app/compare.py) · [Regression tests](../tests/test_compare.py)

---

[Previous ← The test that never ran](30-discovery.md) | [Field Guide](README.md) | [Next → Where did the spare slots go?](32-capacity.md)
