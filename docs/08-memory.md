# Phase 8 | How does one team pick up another team's work?

In [Phase 7](07-parallel.md), each parent waited for its children and combined
their reports. After the program exited, a new team had to start over.
Now a named project can carry two kinds of information between runs.

| Kind | Portfolio example | Who sees it |
| --- | --- | --- |
| Shared decision | The audience is recruiters | Every agent working on this revision |
| Artifact | The content designer's answer to the introduction assignment | A later agent with that same assignment |

## Try three runs

Use a fresh project name for the version numbers below. All commands run
offline. The audience choices are `general` (default), `recruiters` and
`classmates`.

### 1. Set a decision once

    python -m app.delegate --project portfolio --workers 2 --audience recruiters

Both the content designer and the layout designer know the audience.
The first recommends leading with a relevant skill. The second asks for a
measurable result on each project card. The coordinator publishes their
answers, the other contributions and the final brief together as version 1.

### 2. Give a new team an overlapping goal

    python -m app.delegate --project portfolio --workers 2 "Plan the introduction and contact"

The new goal omits the audience. The team inherits **recruiters**. Look for
`Prior match from Content designer` under Copywriter. The coordinator's
goal changed, but both teams gave someone the assignment
`Plan the portfolio introduction.` The offline copywriter reuses the earlier
answer. The contact editor creates a fresh recommendation.

### 3. Change the audience

    python -m app.delegate --project portfolio --audience classmates "Plan the introduction and contact"

The two assignments still match by text. Their intended readers changed,
so neither old answer is offered. The new introduction focuses on a course
and a topic to explore with peers. Version 2 remains available.

## Inspect or export an artifact

    python -m app.workspace portfolio --history
    python -m app.workspace portfolio --version 2
    python -m app.workspace portfolio --version 2 --json
    python -m app.workspace portfolio --version 2 --artifact AGENT_ID

Replace `AGENT_ID` with the identifier printed beside a role in the second
command. The last command prints just that agent's answer. Add `--json` for
its assignment, parent ID, call count, answer and child tree. Omit
`--version` to read the latest revision. Reading saved work makes no model
calls. These artifacts are text contributions, not executable files.

## Follow the data through Python

1. In [delegate.py](../app/delegate.py), `--project` opens a [Workspace](../app/workspace.py).
   `Memory` reads the latest completed revision once, before scheduling agents.
   A new audience overrides the saved choice for this run.
2. Each worker receives the same starting snapshot. It can consult its
   assignment through `Memory.context`. Parallel siblings cannot see each
   other's unfinished drafts. Parents still get the current reports through
   [the Phase 7 scheduler](../app/delegation.py).
3. Matching ignores capitalization and repeated whitespace. Punctuation,
   changed wording and paraphrases can prevent a match. Duplicate assignments
   are ambiguous, so neither prior answer is selected. Older revisions are
   available for inspection but excluded from automatic lookup.
4. Offline agents reuse previous offline answers when solving directly.
   Parents recombine current child reports. The match count measures available
   references, not calls saved. Live agents can revise or ignore a reference.
5. After the entire tree succeeds, `Workspace.publish` saves a new SQLite row.
   Failed runs leave the last completed revision intact.

## Two runs try to publish at once

Suppose both teams read version 3. The first starts a short write transaction,
checks that version 3 is still current and publishes version 4. The second
gets the write lock, sees version 4 and stops with a conflict. Inspect the
new version before rerunning. There is no automatic merge or paid retry.
This protects stored revisions. It cannot determine whether two agents'
recommendations contradict each other.

## Privacy and live use

Named projects save goals, assignments, answers and run metadata locally
in `.originmind/projects.sqlite3`. This database is ignored by Git and
unencrypted. Project names separate records within a checkout. They provide
no access control. Avoid sensitive inputs. Omit `--project` to skip project
storage altogether.

With `--provider openai`, a named project also requires `--share-memory`.
That permits sending the audience, matching previous answer and author
alongside the usual task and current reports. The request size and spending
limits still apply. A conflict after paid calls cannot reverse their cost.

Run `python -m unittest -v tests.test_workspace` to test cross-run reuse, isolation,
failed teams, concurrent publication and a simulated OpenAI request.
