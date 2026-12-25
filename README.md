<p align="center"><img src="banner.svg" alt="OriginMind: write, question, check" width="100%"></p>

# OriginMind

**Learn how a team of AI agents can catch a mistake that one reviewer misses.**

[![Tests](https://github.com/rehanhsn/OriginMind-ORCH/actions/workflows/tests.yml/badge.svg)](https://github.com/rehanhsn/OriginMind-ORCH/actions/workflows/tests.yml) · [MIT license](LICENSE) · Python 3.10+ · no API key needed

A small, readable multi-agent system built for learning, not production. It runs offline with **scripted** agents that follow fixed rules.

## See a mistake get caught

The task: tell a player how to "mark target" with the F key. The first draft wrongly says to press it twice.

```sh
python -m app.benchmark --case extra-step-F
```

The end of the output:

```text
Explain how to mark target with F in at most 44 characters.
Shared first draft: Press F twice to mark target.
A Press F twice to mark target.
B Press F twice to mark target.
C Press F twice to mark target.
D Press F to mark target.
   Use exactly 'Press KEY to ACTION.' or 'KEY: ACTION'.
```

A writer alone (A), self-review (B) and an independent critic (C) all let it through. Adding a **verifier**, a fixed-rule check (D), catches it.

## Why it matters

An agent can sound confident and still be wrong, and more agents do not help if they simply agree. The idea is to **trust checks, not claims**.

## How it works

```mermaid
flowchart LR
    W[Writer drafts] --> C[Critic reviews]
    W --> V[Verifier checks]
    C --> D{Both pass?}
    V --> D
    D -- no: feedback --> W
    D -- yes --> A[Accepted]
```

The loop also stops, unresolved, if the draft stops changing or reaches the revision limit.

The project builds on this loop with planning, delegation to specialists, parallel work, saved versions, API tests, code repair and a router that picks a strategy. **Not every path is fully checked:** some routed hints and all delegated briefs are returned without a final independent check.

## Results

**In scripted tests, adding the verifier to an independent critic raised success from 55/60 to 60/60.** The verifier and scripted writer share templates, which favours this result.

| Strategy | Success | Rewrites |
| --- | ---: | ---: |
| A: writer only | 20/60 | 0 |
| B: self-review | 40/60 | 20 |
| C: independent critic | 55/60 | 40 |
| D: critic and verifier | 60/60 | 50 |

The router also solved all 24 of its test cases with 76 total steps, against 112 when always using D. [Full results and how to reproduce them](docs/guide.md#results)

## Try it

You need Git and Python 3.10+. If `python` is not found, use `python3`.

```sh
git clone https://github.com/rehanhsn/OriginMind-ORCH
cd OriginMind-ORCH
python -m app.demo
```

Then try five more things:

| Task | Command |
| --- | --- |
| Let the router choose and run | `python -m app.route --draft "Press J twice to jump."` |
| Improve a sample game hint | `python -m app.team --draft "Press J or K to jump."` |
| Build a sample portfolio brief | `python -m app.delegate --workers 2` |
| Test the built-in demo API | `python -m app.integrate --execute` |
| Repair the demo function | `python -m app.integrate --repair-code offline --project lab` |

## Limitations

- Results come from scripted agents and small examples. They do not predict real model quality, speed or cost.
- Offline portfolio briefs cover only introduction, contact, project cards and keyboard navigation.
- API tests and code repair work on built-in demos, not your own code.
- The optional [live mode](docs/guide.md#live-mode-paid) is paid, **sends task data to OpenAI** and is untested.
- Planning is scripted, and there is no web interface.

## Learn more

- [Guide](docs/guide.md): options, exit codes, router, live mode, troubleshooting
- [Commands](docs/commands.md) and [first lesson](docs/01-agents.md)
- [Roadmap](docs/roadmap.md)

## Contributing and contact

Run `python -m unittest -q` before proposing a change. For questions or bugs, [open an issue](https://github.com/rehanhsn/OriginMind-ORCH/issues). Never commit API keys.
