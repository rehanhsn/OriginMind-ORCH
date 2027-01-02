![OriginMind — Agreement is not proof.](docs/originmind-atlas.svg)

# OriginMind

**When does a second opinion help?** OriginMind lets you compare how software agents review answers and repair Python code. See which mistakes they catch and how many rewrites they need.

**Python 3.10+** · Scripted offline demos · No API key

[Try the review lab](https://originmind-orch.rehanhasan-ai.workers.dev/lab) · [Two-minute walkthrough](docs/review-lab.md) · [Visual tour](https://originmind-orch.rehanhasan-ai.workers.dev/) · [Field guide](docs/README.md) · [MIT license](LICENSE)

## Can you spot the extra step?

The player needs **one** keypress. The writer suggests “Press F **twice** to mark target.” Both the writer and a separate critic approve it. A strict check allows only two sentence patterns. Neither permits “twice,” so the writer tries again.

<details>
<summary>Watch the four approaches in 12 seconds</summary>

![The writer, self-review and critic keep “twice.” Only the critic plus a strict check produces “Press F to mark target.”](docs/one-mistake.gif)

</details>

## Run the example

In a virtual environment, install [OriginMind v0.5.0](https://pypi.org/project/originmind/0.5.0/) and run the first case. If your system uses `python3`, use it for both commands.

```sh
python -m pip install originmind==0.5.0
python -m originmind benchmark --case extra-step-F
```

At the end of the output, compare **C** (critic) with **D** (critic plus strict check).

```text
C Press F twice to mark target.
D Press F to mark target.
```

<details>
<summary>Run from source instead</summary>

```sh
git clone https://github.com/rehanhsn/OriginMind-ORCH.git
cd OriginMind-ORCH
python -m app benchmark --case extra-step-F
```

From the repository root, replace `python -m originmind` with `python -m app` in the examples below.

</details>

## What did the extra check catch?

Across 60 scripted hints, the strict check helped the critic get **five more answers right**. It also led to **ten more rewrites**, five of which changed answers that were already correct.

| Approach | Correct hints | Rewrites |
| --- | ---: | ---: |
| Writer alone | 20/60 | 0 |
| Writer checks its own work | 40/60 | 20 |
| Separate critic | 55/60 | 40 |
| Critic plus strict check | 60/60 | 50 |

The writer and strict checker share two templates. This favors the checker and can rule out valid paraphrases. The scores describe these scripted tasks only.

Run `python -m originmind benchmark` to [reproduce the results](docs/05-benchmarks.md).

## When does the critic help?

“**Never** press U to unlock gate” has the right key and action and fits the length limit. A basic check accepts it. The critic spots the word that reverses the instruction.

On [24 different hints](docs/31-review.md), we gave each checker the same drafts with and without a critic.

![Adding a critic raised the basic check from 12 to 20 correct hints out of 24. The strict check scored 24 both ways.](docs/review-comparison.svg)

With basic checks, the critic corrected **eight more hints** for 11 extra rewrites. With strict checks, it added **two rewrites** without improving the score. Both experiments allow at most one rewrite per hint. Performance with live models remains an open question.

<details>
<summary>Replay the second experiment</summary>

```sh
python -m originmind compare --case never
python -m originmind compare
```

The output calls the basic check `literal` and the strict check `verify`. Add `--json` to inspect individual decisions.

</details>

## Can a new test catch a bug in Python code?

Thirteen items need **three boxes** if each box holds six. A shipping function rounds down to two and still passes its original tests. Watch a new test expose the missing box.

```sh
python -m originmind example repair
```

The demo runs real Python tests against two scripted proposals. The second passes six tests and ends in `review`, leaving the changes for you to inspect.

<details>
<summary>Explore planning, teamwork, memory and repair</summary>

| Experiment | Command |
| --- | --- |
| Choose a review strategy | `python -m originmind run --draft "Press J twice to jump."` |
| Identify an ambiguous key | `python -m originmind team --draft "Press J or K to jump."` |
| Divide a portfolio brief between specialists | `python -m originmind delegate --workers 2` |
| Save a brief for a future run | `python -m originmind delegate --project portfolio --audience recruiters` |
| Investigate a request that returns an empty list | `python -m originmind integrate --execute` |
| Repair a built-in function | `python -m originmind integrate --repair-code offline --project lab` |

Commands with `--project` save local data. If your home directory is read-only, set [`ORIGINMIND_HOME`](docs/28-package.md) to a writable folder.

Some [routing paths](docs/12-routing.md) and delegated briefs skip the final independent check. See [project memory](docs/08-memory.md) for what gets saved and [all commands](docs/commands.md) for more examples.

</details>

**Before using your own data** · Only run tests on code you trust. Temporary copies do not isolate code from your account. [Optional live mode](docs/guide.md#live-mode-paid) sends task data to OpenAI and may incur charges.

## What happens when the original is already right?

In the [paired experiment](docs/38-meaning.md), the router kept all nine valid drafts unchanged. It recognizes “store the document” as another way to say “save document.” These nine pairs helped shape the rules. They are regression tests, so we still need fresh examples.

Try F12 in the lab or run `python -m originmind unseen --pairs` after installation. Run `python -m originmind reliability --projects --check` to [compare 64 hints and six repairs](docs/41-reliability.md). See [what changed](CHANGELOG.md) or [download the v0.5.0 release](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.5.0).

**v0.6.0 from source** · [Use OriginMind from Python](docs/42-sdk.md) to check a shipping quote against your own rules and inspect each attempt.
See how [Release Check](docs/43-release-check.md) uses the installed SDK to catch outdated installation instructions in this repository.
For paid requests, [choose a model provider and set a spending limit](docs/44-providers.md). Run `python -m originmind providers` after installing the checkout to [test the grader offline](docs/45-provider-comparison.md).

[See the shipping and API checks](docs/validation.md) · [Contribute an experiment](CONTRIBUTING.md) · [Starter issues](https://github.com/rehanhsn/OriginMind-ORCH/milestone/1) · [Share a first run](https://github.com/rehanhsn/OriginMind-ORCH/issues/50)

## Found a case the checks miss?

[Open an issue](https://github.com/rehanhsn/OriginMind-ORCH/issues) with the task, the draft and what you expected the reviewer to catch. Leave out private data and API keys. For code changes, run `python -m unittest -q` from the repository root.

[Package guide](https://originmind-orch.rehanhasan-ai.workers.dev/package) · [Roadmap](docs/roadmap.md)
