![OriginMind — Agreement is not proof. Writer, critic and verifier connected on a sphere of ink.](docs/originmind-atlas.svg)

<p align="center">
  <a href="https://originmind-orch.rehanhasan-ai.workers.dev/"><strong>Explore the knowledge sphere ↗</strong></a> ·
  <a href="docs/README.md">Field guide</a> ·
  <a href="docs/roadmap.md">Roadmap</a>
</p>

# OriginMind

Can two AI agents agree on a wrong answer? **OriginMind** is a small Python project that lets you see when a second opinion helps and when a separate check catches what both agents missed.

**Python 3.10+** · Runs offline · No API key needed · [MIT license](LICENSE)

## One word changes the game

A player needs to press **F once** to mark a target. Follow the instruction through the team.

| Role | What happens |
| --- | --- |
| Writer | Drafts “Press F **twice** to mark target.” |
| Critic | Approves the draft. The extra press slips through. |
| Verifier | Checks the wording against the task rules and rejects “twice.” |
| Writer | Revises the hint to “Press F to mark target.” It passes. |

If the draft stops changing or the team runs out of revisions, the task stays **unresolved**.

## Try it in a minute

```sh
git clone https://github.com/rehanhsn/OriginMind-ORCH.git
cd OriginMind-ORCH
python -m app.benchmark --case extra-step-F
```

The command shows four approaches side by side. Look for the one that removes **twice**.

## What changed across 60 hints?

| Approach | Correct | Rewrites |
| --- | ---: | ---: |
| Writer alone | 20/60 | 0 |
| Writer reviews its own work | 40/60 | 20 |
| Independent critic | 55/60 | 40 |
| Critic + verifier | **60/60** | 50 |

The verifier caught five more mistakes at the cost of ten extra rewrites. These are **scripted examples**. The writer and verifier share templates, which favors the result. [See how to reproduce it](docs/guide.md#results).

<details>
<summary><strong>Explore the other demos</strong> · routing, teamwork, memory and repair</summary>

| Try this | Run from the project folder |
| --- | --- |
| See how the team chooses a review strategy | `python -m app.route --draft "Press J twice to jump."` |
| Watch a critic spot an unclear instruction | `python -m app.team --draft "Press J or K to jump."` |
| Split a portfolio brief between specialists | `python -m app.delegate --workers 2` |
| Save a brief for a future team | `python -m app.delegate --project portfolio --audience recruiters` |
| Find out why a successful request returns an empty list | `python -m app.integrate --execute` |
| Repair the built-in demo function | `python -m app.integrate --repair-code offline --project lab` |

[All commands](docs/commands.md) · [How project memory works](docs/08-memory.md)

</details>

## Where the checks stop

The [interactive website](https://originmind-orch.rehanhasan-ai.workers.dev/) explains seven features. Run the Python demos locally to see the agents work. Some routed hints and all delegated briefs skip the final independent check.

The offline examples cover a small set of tasks. [Optional live mode](docs/guide.md#live-mode-paid) sends task data to OpenAI, costs money, and is untested.

---

**Contributing** · Run `python -m unittest -q` before proposing changes. Keep API keys out of commits. [Report an issue](https://github.com/rehanhsn/OriginMind-ORCH/issues)
