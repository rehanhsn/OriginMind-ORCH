# Phase 3 | Connect a real writer and critic

In Phase 1 we wrapped functions in agents. Phase 2 put a validated plan and
a shared call limit around those agents. Phase 3 changes the functions that
write and review a hint. Python still controls the order and the stopping rules.

## Run the two modes

From the repository root, these commands work without credentials or network access.

    python -m app.team
    python -m unittest -v

For live mode, the app reads `OPENAI_API_KEY` from the process environment
first, then from a single-line assignment in the ignored `.env.local` file
in the repository root. See [models.py](../app/models.py). Keep credentials local. Use a project key
with model access and check its expiry and billing before running.
The next command sends sample data to OpenAI and can incur charges.

    python -m app.team --provider openai --max-revisions 0 --max-calls 5

This permits a single round. Five agents run, but only **two requests**
go to the API. The writer gets the goal, previous draft and feedback.
The critic gets the original goal and current draft in a fresh request.
Only these two language tasks use a model.

| Step | Who performs it? | What happens? |
| --- | --- | --- |
| Coordinate | Python | Count calls and start the planner |
| Plan | Python | Validate the proposed dependencies and limits |
| Write | GPT-6 Luna | Produce a draft as JSON |
| Critique | GPT-6 Luna | Return evidence and suggested fixes, or an empty list |
| Verify | Python | Check the key, length and permitted hint format |

## Follow one round in the code

1. In [team.py](../app/team.py), `main` creates `OpenAIRoles` only when the user chooses
   OpenAI. The factory receives `roles.write` and `roles.critique`. Both are
   methods bound to the same client, with separate instructions and inputs.
2. In [models.py](../app/models.py), `_ask` builds a JSON request for the
   [Responses API](https://developers.openai.com/api/docs/quickstart).
   It sets low reasoning effort, limits the output to 512 tokens, requests
   `store: false` and passes a strict schema in `text.format`. The HTTPS
   request goes to `api.openai.com/v1/responses`. The key travels in the
   authorization header. The model receives no tools or file access.
3. [usage.py](../app/usage.py) reserves capacity before sending the request. It
   records reported token counts even when the model declines or runs out
   of output tokens. The client does not retry a failed HTTP request.
4. Back in `parse_reply`, we check completion, refusal and response structure.
   The role methods check field names, lengths and types. A broken review
   cannot silently become an approval. See [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs).
5. [orchestrator.py](../app/orchestrator.py) combines the critic's feedback and
   verifier's failures for the next writer call. Only a clean review and a
   clean verification allow acceptance. The loop also stops on an unchanged
   draft or when revisions run out.

### What JSON buys us

The writer returns an object the application can read directly.

~~~json
{"draft": "Press J to jump."}
~~~

A successful critic response has an empty `findings` array. For a flawed
draft, each finding separates the evidence from a proposed repair.

~~~json
{"findings": [{"evidence": "The hint omits the action.", "fix": "Include jump."}]}
~~~

Valid JSON can contain incorrect advice. For this small live experiment,
the verifier accepts only `Press KEY to ACTION.` or `KEY: ACTION` with the
exact task values and a valid length. This catches contradictory additions
but can reject valid paraphrases. Offline mode retains the Phase 2 checks.
Use the same scoring rules for all variants in future quality comparisons.

## What the first live run cost

In the first J/jump trial, the writer produced `Press J to jump.` and the
critic raised no issues. The verifier accepted the first draft.

| Request | Input tokens | Output tokens | Estimated USD |
| --- | ---: | ---: | ---: |
| Writer | 103 | 59 | $0.0000398 |
| Critic | 136 | 12 | $0.0000196 |
| Total | 239 | 71 | $0.0000594 |

The [standard Luna rates](https://developers.openai.com/api/docs/models/gpt-6-luna)
used here are $0.10 per million uncached input tokens and $0.50 per million
output tokens. This trial had no cache reads or writes. The calculation is
`(239 × 0.10 + 71 × 0.50) / 1,000,000`. Reasoning tokens are already
included in output. The estimator also handles cache reads at $0.01 and
short cache writes at $0.125 per million tokens.

We separately asked the critic to review `Press J to crouch, not to jump.`
It identified the contradiction and recommended the intended action. This
single additional request used 141 input and 70 output tokens ($0.0000491).
One successful example cannot establish a general accuracy rate.

## Two independent limits

- **Agent calls.** Phase 2 counts every role. Two setup calls plus three calls
  per round give a maximum of eleven with two revisions.
- **API requests.** Each live round uses two requests. The app allows at most
  six per run, reserves $0.001 for each before sending, and limits each JSON
  body to 4,096 bytes. Local spending limits are $0.01 per run, $0.20 per UTC
  day and $5 per UTC calendar month. A plan can pass validation and still
  stop later if the shared daily or monthly balance runs low.

The ignored SQLite file `.originmind/usage.sqlite3` records day, role, run ID,
token counts and estimated cost. It contains no prompts or credentials.
SQLite serializes budget reservations so simultaneous runs in this checkout
see each other's pending spend. If usage is unavailable, the full reservation
remains against the local limits. Unconfirmed usage is displayed separately.

These limits apply to this local ledger only. Other checkouts and external
API use are outside its scope. Price changes or differences in billed usage
can affect the actual invoice. Check [API usage](https://platform.openai.com/usage)
for account totals. No billing settings are changed by this program.

## Read a failed run

Exit 0 means accepted, 1 means unresolved, 2 means invalid arguments or plan,
and 3 indicates a credential, API, response or budget failure. An expired
key can cause HTTP 401. HTTP 429 can indicate a rate limit or unavailable
credits. The CLI omits raw HTTP error bodies.

In [test_models.py](../tests/test_models.py), follow
`test_live_revision_uses_separate_requests_and_tracks_cost`. It supplies four
simulated replies for two rounds. The test checks what each agent sees and
what the meter records without spending API credits.
