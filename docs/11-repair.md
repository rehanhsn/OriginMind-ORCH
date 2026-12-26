# A fix that survives a rename

The [integration suite](10-execution.md) can catch a wrong setting. What if the
client itself needs a change? The writer proposes
the Python source of one function. The tester runs it with the API response
and additional inputs. The workspace stores the passing source with the
project. Your repository files stay unchanged during the experiment.

## Start with a failing example

    python -m app.integrate --repair-code offline --max-proposals 0

This command intentionally exits 1. The interface and runtime checks pass
first. The code trial then substitutes this faulty extractor in the client.

```python
def extract(rows, field):
    return [row['id'] for row in rows]
```

For a row like `{"user_id": 2}`, looking up `id` raises a missing-key error.
The trial driver reports that no list was returned. The default trial fails
four of nine checks. Two failures involve the API example and two involve
different keys with deliberately misleading values under `id`.

## Give the writer one attempt

    python -m app.integrate --repair-code offline --max-proposals 1 --project extractor-lab

The offline writer supplies this repeatable proposal.

```python
def extract(rows, field):
    return [row[field] for row in rows]
```

The difference is the quotes. The first expression always looks for a key
named `id`. The second reads the key supplied by the caller. The replacement
passes the six HTTP and SQLite suite checks and three extra extractor cases
covering an alternate key with duplicates, mixed types and an empty list.

## Where the LLM joins the loop

    python -m app.integrate --repair-code openai --max-proposals 1

This optional command uses the existing [OpenAI adapter](../app/models.py) and
[usage meter](../app/usage.py). It needs your own authorized credential and can
incur charges. Use a fresh project or omit the project name to observe a
new proposal. A passing saved function requires no model request.

1. The tester records the observed and expected values for each failed check.
2. [CodeWriter.propose](../app/code_repair.py) sends the fixed programming task,
   the current function and failure evidence. The structured reply contains
   one source string. The request excludes credentials from the prompt,
   unrelated files and project history.
3. The local validator parses the Python, regenerates its canonical text and
   matches the entire function against a small grammar. Rejected proposals
   never reach the interpreter. The next request can include rejection feedback.
4. The tester runs accepted candidates in a temporary directory. If a candidate
   hardcodes `user_id`, the default API example passes but the alternate key
   and mixed-type tests fail. The next proposal receives that narrower evidence.
5. Only a passing candidate becomes the project's source artifact. Each named
   publication repeats the suite before saving. An unchanged candidate stops
   the loop. Failed attempts leave the prior revision intact.

The initial trial is free. Each live proposal costs one model request. The
default limit is two proposals, configurable from zero to three. The
contract and runtime checks have separate budgets. Both must pass
before any model request. All automated OpenAI tests use simulated replies.

## See whether the change generalizes

    python -m app.integrate --project extractor-lab --id-field member_key
    python -m app.workspace extractor-lab --version 1 --json
    python -m app.workspace extractor-lab --version 2

Version 2 reuses the saved function and runs the tests with a different ID
field. Without an explicit writer, a failed replay stops with no new revision.
In JSON, inspect `code_repair.attempts` for the evidence, `code_repair.source`
for the accepted function and `accepted` for the overall result. The outer
`status` still describes the interface contract.

## What keeps the trial bounded?

The accepted grammar permits one exact signature and one list comprehension
over rows. It allows a field parameter or a literal identifier, with forward
or reversed iteration. Calls, imports, decorators and extra statements are
outside the grammar. Only the canonical text is staged alongside a trusted
JSON driver. Each invocation uses a separate Python process with a five-second
timeout, isolated mode and a minimal environment without the API key.

This is a restricted exercise. A temporary directory and Python isolated
mode do not provide an operating-system sandbox for arbitrary programs.
The function runs during project verification and replay. It does not
rewrite the production client or execute unrestricted model-generated code.

Run `python -m unittest -v tests.test_code_repair` to inspect retries, rejection,
cleanup, request limits and verification of saved source.

---

[Field Guide](README.md) | [Next → How much review is enough?](12-routing.md)
