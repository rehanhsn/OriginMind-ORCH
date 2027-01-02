# What happens when a model call fails?

A customer spends exactly $50. The shop promises free shipping from $50.
A model can draft the answer, but the shop still owns that rule. What if
the model times out, the critic uses a second provider or the next attempt
would exhaust the budget?

## How do I try one paid request?

Install the development SDK from a checkout with `python -m pip install .`
in a fresh Python 3.10+ environment. The live SDK starts at `0.6.0.dev1`.
The [offline example](42-sdk.md) still works without credentials.

Choose the provider explicitly. Supply your own key through your application's
environment or secret manager. Never commit a key or include one in a task.

| SDK name | Model | Credential | API |
| --- | --- | --- | --- |
| `openai` | `gpt-6-luna` | `OPENAI_API_KEY` | [Responses](https://developers.openai.com/api/reference/resources/responses/methods/create/) |
| `anthropic` | `claude-haiku-5-5` | `ANTHROPIC_API_KEY` | [Messages](https://platform.claude.com/docs/en/api/messages/create) |

Environment variables take precedence. When a variable is absent, the
installed package looks in `.env.local` under `ORIGINMIND_HOME` or
`~/.originmind`. Running the checkout as `app` uses the checkout's ignored
`.env.local`. Each provider reads its own variable.

The following example can send **one paid request**. Both checks run in
Python. One checks the format and one knows exactly which answer is correct.

```python
from originmind import LiveLimits, Orchestrator

team = Orchestrator(max_revisions=0)
limits = LiveLimits(max_requests=1, max_cost_usd=0.001, max_retries=0)

def critic(task, draft):
    return () if draft.isupper() else ("Use capitals.",)

def verifier(task, draft):
    return () if draft == "FREE" else ("Apply the inclusive threshold.",)

result = team.review(
    "An order of $50 or more ships free. For a $50 order reply with exactly FREE.",
    worker="openai",
    critic=critic,
    verifier=verifier,
    limits=limits,
)

if result.verified is True:
    print(result.answer)
elif "error" in result.details:
    print(result.status, result.details["error"]["code"])
else:
    print(result.status, "Quote withheld")
print(result.metrics["api_calls"], result.metrics["estimated_usd"])
```

One live OpenAI run returned `FREE` using 92 input and 12 output tokens.
At the rates below that was an estimated $0.0000152. The Anthropic adapter
was tested with simulated responses. One example cannot establish accuracy
or predict the cost of every call.

## Which parts can I switch?

| Call | What goes to a provider | What comes back |
| --- | --- | --- |
| `team.generate(task, provider="anthropic", limits=limits)` | The task | A draft with `verified=None` |
| `team.plan(task, provider="openai", limits=limits)` | The request and step limit | A locally validated plan or a question. Nothing executes. |
| `team.review(task, worker="openai", critic="anthropic", verifier=verifier, limits=...)` | The task goes to both providers. The critic receives the draft and the worker receives previous drafts and feedback on revision. | An answer only if both checks approve |

The third example needs **at least two requests** for a successful review.
With a one-request limit, the critic cannot run and the draft is withheld.
For one revision with two live roles, allow up to four requests before
transport retries. Supply a callback instead of a provider name to run that
role yourself. The verifier must always be a callback.

Only send data you are authorized to share with each selected provider.
OriginMind checks for both credentials before the first request. It never
switches providers after a failure. The SDK does not run a proposed live
plan through `run()`. That method still plans and runs offline demonstrations.
`static_only=True` prevents live SDK calls. Your callbacks remain responsible
for their own network activity, costs and exceptions.

## Does a retry count as another revision?

No. A **revision** starts with feedback on an actual draft. A **retry**
resends the same request after a transport or service failure. Each HTTP
attempt counts toward the same request and spending limits for this call.

| Setting | Default | Scope |
| --- | --- | --- |
| `max_requests` | 6 | Across all roles, retries and revisions in one operation, configurable from 1 to 64 |
| `max_cost_usd` | $0.01 | Estimated spend plus pending reservations for this operation, configurable from $0 to $5 |
| `max_retries` | 0 | Up to two extra attempts per model request |
| `timeout_seconds` | 30 | Socket timeout per attempt, configurable from 1 to 60 seconds |
| `Orchestrator(max_revisions=...)` | 2 | Up to two revisions after the initial draft |

Before sending, the SDK reserves $0.001 for a request of at most 4,096
serialized bytes and 512 output tokens. The meter settles the reservation
using reported tokens even if the reply is later rejected. Without usable
token counts, the reservation stays in the local ledger. For example, a
timeout under a $0.001 limit leaves no room for a second attempt.

The SDK and CLI share `usage.sqlite3` in the same data directory. They use
the existing daily $0.20 and monthly $5 limits on UTC dates. Separate
machines or data directories have separate ledgers. These are local
estimates. Providers control billing, prices can change and a timeout
can still incur a charge. A response above the reservation is recorded at
its estimated cost and stops the operation.

For these short requests, the [OpenAI](https://developers.openai.com/api/docs/pricing)
and [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing)
standard rates used here are $0.10 per million uncached input tokens and
$0.50 per million output tokens. Cache reads use $0.01 per million.
Writes use $0.125 per million, or $0.20 for Anthropic one-hour writes.
The SDK assumes the higher Anthropic write rate if the duration is unknown.

## What should my application do next?

Read `result.status` before displaying an answer. `blocked` means a local
check prevented a request. `failed` means the operation could not finish.
Both withhold the answer. Inspect `result.details["error"]` for the role,
provider, code, message and optional HTTP status. Review outcomes such as
`stalled` and `revision limit` still mean the checks rejected a draft.

| Error code | What to check |
| --- | --- |
| `credentials`, `authentication`, `permission` | Confirm the selected provider's key and project access. No automatic retry. |
| `budget`, `request_size` | Inspect remaining funds, request count or input size. |
| `timeout`, `connection`, `http`, `rate_limit` | Check service health and limits. A retry can cost money. |
| `refused`, `incomplete`, `invalid_response` | Withhold the answer. Check the task or expected schema. |
| `invalid_usage`, `ledger`, `accounting` | Inspect the local ledger and provider usage before trying again. |

When retries are enabled, the SDK waits 0.5 seconds and then 1 second for
transient connections, timeouts or HTTP 408, 500, 502, 503, 504 and 529.
HTTP 429 requires a numeric `Retry-After`. A longer server delay takes
precedence up to 10 seconds. Unrecognized or longer delays stop the run.
TLS failures, refusals and malformed responses never trigger a retry.

`result.details["retries"]` counts extra sends. `result.metrics` separates
confirmed `estimated_usd` from `reserved_usd` and groups calls by role,
such as `openai.worker`. Provider errors omit credentials, prompts and
response bodies. Successful review histories can contain sensitive text.
Keep those histories out of application logs unless reviewed.

To measure two providers on identical prompts, see the
[paired comparison](45-provider-comparison.md).
