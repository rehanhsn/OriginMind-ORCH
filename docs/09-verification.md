# When interfaces disagree

The [workspace](08-memory.md) prevents concurrent writers from overwriting a revision.
Two saved contributions can still disagree about what to call a user ID.
An interface contract makes those assumptions explicit.

## Follow one conflict from detection to correction

    python -m app.integrate

Open [the input file](../examples/users.json) next to the output. The goal
describes a user list. The requirements specify what the parts must share.

| Field | Frontend | Backend | Database | Required |
| --- | --- | --- | --- | --- |
| API path | **/users** | /api/users | Not applicable | /api/users |
| ID field | user_id | user_id | **id** | user_id |
| ID type | integer | integer | **string** | integer |

1. **Inspect.** The integration verifier records each conflicting field,
   every responsible component's observed value and the required value.
2. **Assign.** The frontend receives one correction. The database specialist
   receives both ID corrections in a single assignment. The backend already
   matches the contract and gets no work.
3. **Edit.** The two specialists can work concurrently. Each gets a private
   copy of its own proposal. An edit outside the assigned fields is rejected.
4. **Recheck.** The verifier reads the combined proposals again, including
   the unchanged backend. Only a clean check produces a verified contract.

That is **four agent calls**. The two inspections count as separate calls,
as do the two edits. The initial proposals come from the JSON file. See
[integration.py](../app/integration.py) for the agent factory, inspection rules
and correction loop. Use `--json` for the artifacts and findings at each check.

## What if the correct answer is unclear?

    python -m app.integrate --spec examples/ambiguous.json
    python -m app.integrate --spec examples/ambiguous.json --id-field user_id

In [this example](../examples/ambiguous.json), two roles use `user_id` and
one uses `id`. There is no requirement for the field name. The first run
stops with `needs decision` and exit 1 before any edits. The second command
adds a rule. Now the database specialist can fix the disagreement.

| Evidence | Decision |
| --- | --- |
| Explicit requirement, even when every agent disagrees | Correct every mismatching or missing value |
| No requirement, all participating agents supply the same value | Accept their shared value |
| No requirement, a value differs or is missing | Stop and request a decision |
| A correction repeats an earlier failing state | Stop as stalled |
| A conflict remains after the edit budget | Stop at the revision limit |

## See the publication check protect a project

Use a fresh project name. All commands are offline.

    python -m app.integrate --project users
    python -m app.integrate --project users --endpoint /v2/users --max-revisions 0
    python -m app.workspace users --history
    python -m app.integrate --project users --endpoint /v2/users
    python -m app.workspace users --version 2 --json

The first run saves version 1. The second changes the required endpoint
but disables editing. Both developers still agree on the old endpoint.
The verifier rejects their shared answer and the history still has only
version 1. Allowing the normal correction round updates both proposals and
saves version 2. The database has no endpoint and needs no changes.

[Workspace.publish](../app/workspace.py) recomputes compatibility from the final
artifacts and checks the displayed answers before writing. This extra local
check is outside the agent call count. The workspace transaction also rejects
stale writes. Use a different project name for a portfolio brief.

## Try your own specification

Copy `examples/users.json` and change the values. Run
`python -m app.integrate --spec examples/users.json --json` with your file path.
The three role names are fixed. Paths start with a slash. ID names use
letters, digits and underscores with a nonnumeric first character. The ID
types are `integer`, `string` and `uuid`. Every artifact must be present.
An omitted field can be supplied by an explicit requirement.

For an existing project, omitting `--spec` reuses the most recent verified
proposals. A new specification replaces the goal and proposals and overrides
only the requirements it supplies. Command-line rules take precedence over
both. The available overrides are `--endpoint`, `--id-field` and `--id-type`.
Choose 0–2 correction rounds (default 1) and 1–3 workers (default 2).

Exit 0 means verified, 1 means unresolved, 2 indicates invalid input or a
publication conflict, and 3 indicates a file or storage error. Only successful
named runs create revisions. Use `--json` to inspect a failed run immediately.

## Scope of the guarantee

The verifier checks declared values for a direct mapping across components.
It assumes no ID conversion or database alias. It does not infer rules from
the goal sentence, inspect arbitrary prose, call an API or migrate a database.
Portfolio briefs use their own publication rules. The editor applies
deterministic changes without a model or API key.

Run `python -m unittest -v tests.test_integration` to see the failure cases, including
a deliberately incorrect editor and a changed artifact with a stale success label.

---

[Field Guide](README.md) | [Next → Why HTTP 200 can still fail](10-execution.md)
