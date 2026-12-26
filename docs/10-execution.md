# Why HTTP 200 can still fail

[Contract verification](09-verification.md) checks the path, identifier name and type that the
three specialists agree to use. A client can still receive an HTTP 200 and
fail to display a single record. This exercise shows how to find out why.

## First, observe a failure without changing anything

    python -m app.integrate --execute --max-repairs 0

The verifier resolves interface disagreements first. The tester then runs a
small application with [two deliberate configuration errors](../examples/runtime.json).
The command exits 1 after the initial suite. No project revision is saved.

| Check | Expected | First run | After repairs |
| --- | --- | --- | --- |
| SQLite query order | [2, 10] | [10, 2] | [2, 10] |
| Client decoding a known response | [2, 10] | [2, 10] | [2, 10] |
| GET user list | 200 | 200 | 200 |
| API collection key | users | items | users |
| Client reading the real response | [2, 10] | No list | [2, 10] |
| GET unknown route | 404 | 404 | 404 |

## Let the agents repair and rerun

    python -m app.integrate --execute

**Three failed checks lead to two fixes.** The client reads the known
response successfully, so changing its parser to accept the backend's
incorrect key would hide the API defect. The verifier asks the backend to
write `users` and the database specialist to select ascending order.
The frontend keeps its original setting.

The two edits can run in parallel. The tester starts from a fresh database
and repeats all six checks, including the ones that passed earlier. That
last step catches a repair that breaks previously working behavior.

## Follow the execution in the code

1. [integrate.py](../app/integrate.py) runs the contract checks first. A rejected
   contract never starts the server. The goal and verified artifacts feed
   the execution stage.
2. [execution.py](../app/execution.py) registers a tester, a verifier and three
   specialists. The tester seeds synthetic IDs in reverse order and checks
   SQLite and the client decoder separately.
3. [user_service.py](../app/user_service.py) opens a temporary server on
   `127.0.0.1` using an operating-system-selected port. A Python client
   requests the frontend path. The backend queries SQLite, serializes the
   rows to JSON and responds. The client extracts the configured ID field.
   The server and database close when the suite ends.
4. The verifier compares failures with supported repairs. Only a failing
   component check with a known wrong setting can trigger an edit. If an
   unexplained failure remains or the same failed state repeats, the run
   stops as unresolved. The default allows one repair round, with a maximum
   of two. The contract review `--max-revisions` budget is separate.
5. [workspace.py](../app/workspace.py) runs the suite once more on the proposed
   final settings before writing a named revision. It checks that the
   evidence still matches. This storage check is outside the agent count.

For the default example, contract review uses four agent calls. Runtime testing uses six
more, two calls each for the tester and verifier and one for each editor.
These are local Python calls. There is no paid model request.

## Save the evidence and reuse the repairs

Use a fresh project name, or add `--execute` to an existing interface project.

    python -m app.integrate --execute --project users-lab
    python -m app.integrate --project users-lab --endpoint /v2/users
    python -m app.workspace users-lab --version 1 --json
    python -m app.workspace users-lab --history

Version 1 includes the failed checks, assigned changes and successful rerun.
Version 2 inherits the repaired settings and automatically tests the changed
route. Once a project passes execution, a contract-only update cannot replace
it. An unsuccessful run leaves the last saved version intact. Add `--json`
to the integration command to inspect a failed attempt immediately.

The top-level `status` and `calls` describe contract review. For a run that reached
execution, inspect `accepted`, `execution.status`, `execution.calls` and
`execution.runs`. A clean contract alone is insufficient for acceptance.

## Try a different bug

Copy [runtime.json](../examples/runtime.json) to a new file called
`client.json`. Set the frontend's `read_key` to `items`, leave the backend
writing `items`, and set the database order to `asc`.

    python -m app.integrate --runtime client.json

The client and backend agree with each other. The end-to-end read succeeds,
but the independent checks still catch both violations of the public format.
The verifier requests both changes. This case also appears in
[test_execution.py](../tests/test_execution.py).

Only the client and backend keys (`users` or `items`) and database ordering
(`asc` or `desc`) are editable here. The program runs trusted local code
and reads settings as data. It does not generate source patches, run
arbitrary commands, contact an external API or change a production database.
Passing covers the six checks for the supplied fixtures. It gives no
assurance about authentication, writes, load or unrelated application logic.

---

[Field Guide](README.md) | [Next → A fix that survives a rename](11-repair.md)
