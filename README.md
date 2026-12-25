# OriginMind

OriginMind is a Python project for learning how agents divide work, review
each other's answers and test the result. Its offline router chooses a workflow
for a control hint, portfolio brief or user API exercise and explains the choice.

[Quick start](#quick-start) · [Learning path](#learning-path) · [All commands](docs/commands.md) · [Project notes](docs/notes.md)

## Quick start

Use Python 3.10 or newer. Run these commands from the repository root.
The examples below use the standard library and need no API key.

**Try the router.** Preview a decision, then run the selected strategy.

```sh
python -m app.route --draft "Press J twice to jump." --plan
python -m app.route --draft "Press J twice to jump."
```

[Phase 12](docs/12-routing.md) explains the benchmark comparison and how
to route project work using saved decisions and worker limits.

**Start with one agent.** Watch a writer revise a hint after a reviewer
points out what is missing.

```sh
python -m app.demo
```

**Try the full repair demo.** The client looks for the wrong ID field.
The offline writer proposes a fix. Look for four failed checks on the first
trial and zero on the second.

```sh
python -m app.integrate --repair-code offline --project lab
python -m app.workspace lab --version 1
```

Use a fresh project name to repeat the initial failure. Later runs reuse
the saved fix. The repair exercise accepts a restricted Python function.
[Phase 11](docs/11-repair.md) explains how the checks work.

**Run the test suite.**

```sh
python -m unittest -q
```

## Where to find things

| Folder | Contents | Start here |
| --- | --- | --- |
| [app](app/) | Agents, planning, execution and repair | [Agent](app/agent.py) · [Demo](app/demo.py) |
| [docs](docs/) | Numbered lessons and command reference | [First lesson](docs/01-agents.md) |
| [examples](examples/) | Sample plans, contracts and settings | [User API](examples/users.json) |
| [tests](tests/) | Automated checks for each feature | [Repair tests](tests/test_code_repair.py) |

## Learning path

| Phase | Guide | What you build |
| --- | --- | --- |
| 01 | [Agents](docs/01-agents.md) | A writer that revises a draft |
| 02 | [Planning](docs/02-planning.md) | A team with dependencies and call limits |
| 03 | [Models](docs/03-models.md) | An optional OpenAI writer and critic |
| 04 | [Review](docs/04-review.md) | A critic that cites evidence |
| 05 | [Benchmarks](docs/05-benchmarks.md) | A comparison of four review strategies |
| 06 | [Teams](docs/06-teams.md) | Agents that request specialists |
| 07 | [Parallel work](docs/07-parallel.md) | Independent agents that run together |
| 08 | [Memory](docs/08-memory.md) | A workspace with version history |
| 09 | [Verification](docs/09-verification.md) | A check for conflicting interfaces |
| 10 | [Execution](docs/10-execution.md) | A local API and database test |
| 11 | [Code repair](docs/11-repair.md) | A Python fix tested before saving |
| 12 | [Routing](docs/12-routing.md) | A strategy selector with explanations and an offline evaluation |

## Local data and optional live runs

Project history and usage records stay in `.originmind/`. Keep credentials
in the environment or the ignored `.env.local` file at the repository root.
Live requests can incur charges. [Read the setup and cost guide](docs/03-models.md)
before enabling them.

If you used an earlier branch, the command `python integrate.py` is now
`python -m app.integrate`. The [command reference](docs/commands.md) lists
the updated examples.
