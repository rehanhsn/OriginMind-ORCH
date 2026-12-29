![OriginMind — Agreement is not proof.](docs/originmind-atlas.svg)

# When does a second opinion help?

**OriginMind** is a Python toolkit for testing how a team of software agents reviews and repairs its work. Give each approach the same starting mistake, then see which one catches it and how much extra work it takes.

[Visual tour](https://originmind-orch.rehanhasan-ai.workers.dev/) · [Field guide](docs/README.md) · [Roadmap](docs/roadmap.md) · [MIT license](LICENSE)

## One word changes the instruction

A player needs **one** keypress to mark a target. The writer adds a second one.

> Press F **twice** to mark target.

The writer’s own review and a separate critic both let “twice” through. A stricter check accepts only two sentence patterns. Neither allows the extra word, so the writer tries again.

> Press F to mark target.

A strict format works well for this short hint. What happens when the rules leave more room for interpretation?

## Try it locally

Prefer to skip the clone? Follow the [v0.3.0 quick start](https://originmind-orch.rehanhasan-ai.workers.dev/start.html) or install with `python -m pip install --upgrade originmind==0.3.0`.

The examples below use **Python 3.10+** and the standard library. After cloning, they run offline with scripted agents and no API key.

```sh
git clone https://github.com/rehanhsn/OriginMind-ORCH.git
cd OriginMind-ORCH
python -m app benchmark --case extra-step-F
```

Look at the last four answers. Only **D** removes “twice.” If your system uses `python3`, substitute it for `python` throughout.

## What did the extra check catch?

Across 60 scripted hints, adding the strict check to the critic produced **five more correct answers** and **ten more rewrites**. Five of those extra rewrites changed hints that were already correct.

| Review approach | Correct hints | Rewrites |
| --- | ---: | ---: |
| Writer alone | 20/60 | 0 |
| Writer checks its own work | 40/60 | 20 |
| Separate critic | 55/60 | 40 |
| Critic plus strict check | 60/60 | 50 |

Run `python -m app benchmark` to [reproduce the comparison](docs/05-benchmarks.md).

## What if the check comes first?

Consider “**Never** press U to unlock gate.” A basic check finds the right key and action, and the sentence fits the length limit. The critic catches the word that reverses the instruction.

On a [separate set of 24 hints](docs/31-review.md), we kept the drafts fixed and added a critic to each kind of check.

![Correct hints out of 24. Adding a critic raised basic checks from 12 to 20. Strict checks stayed at 24 with or without a critic.](docs/review-comparison.svg)

With basic checks, the critic corrected **eight more hints** for 11 extra rewrites. With strict checks, it added **two rewrites** and improved no answers.

**Why the results differ** · The writer and strict checker share two sentence templates. That gives the checker an advantage and can rule out valid paraphrases. Both experiments use scripted hints and allow at most one rewrite per hint. They tell us what happened on these examples. Accuracy with live models or other tasks remains an open question.

<details>
<summary>Replay the second experiment</summary>

```sh
python -m app compare --case never
python -m app compare
```

The output calls the basic check `literal` and the strict check `verify`. Use `python -m app compare --json` to inspect individual decisions.

</details>

## From game hints to Python code

How many boxes do you need for 13 items if each box holds six? **Three.** The first shipping function rounds down and passes its original tests. A new test exposes the missing box.

```sh
python -m app example repair
```

The demo runs real Python tests against two scripted proposals. The second passes six tests and ends in `review`, leaving the proposed changes for you to inspect.

<details>
<summary>Explore planning, teamwork, memory and repair</summary>

Run these from the repository root.

| Experiment | Command |
| --- | --- |
| Choose a review strategy | `python -m app.route --draft "Press J twice to jump."` |
| Identify an ambiguous key | `python -m app.team --draft "Press J or K to jump."` |
| Divide a portfolio brief between specialists | `python -m app.delegate --workers 2` |
| Save a brief for a future run | `python -m app.delegate --project portfolio --audience recruiters` |
| Investigate a request that returns an empty list | `python -m app.integrate --execute` |
| Repair a built-in function | `python -m app.integrate --repair-code offline --project lab` |

Some [routing paths](docs/12-routing.md) and delegated briefs skip the final independent check. See [project memory](docs/08-memory.md) for what gets saved and [all commands](docs/commands.md) for more examples.

</details>

**Before using your own data** · Only run tests on code you trust. Temporary copies do not isolate code from your account. [Optional live mode](docs/guide.md#live-mode-paid) sends task data to OpenAI and may incur charges. The results above use offline mode only.

## Found a case the checks miss?

[Open an issue](https://github.com/rehanhsn/OriginMind-ORCH/issues) with the task, the draft and what you expected the reviewer to catch. Leave out private data and API keys. For code changes, run `python -m unittest -q` before submitting.
