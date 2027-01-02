# How can another Python project use OriginMind?

A shop wants to display a shipping quote. The draft says `$5`. It looks like
a price, but the order is exactly $50 and the shop offers free shipping
from $50. How can the shop catch that mistake before a customer sees it?

## How do I install the SDK?

The Python SDK is in the v0.6.0 checkout. The published v0.5.0
package predates this interface. In a fresh Python 3.10+ environment,
install the checkout and run a small example from your own directory.

```sh
python -m pip install /path/to/OriginMind-ORCH
python -m originmind.examples.review
```

Expect `accepted $0 2 attempts`. No API key is needed. Import
`Orchestrator`, `Result` and `Edit` from `originmind`. Keep the same
orchestrator for multiple calls. Each call starts a new history and timer.

For an application with its own package and CI checks, follow
[Release Check](43-release-check.md).
To replace a callback with a paid model, see
[providers and spending limits](44-providers.md). The SDK also exports
the `Provider` type and `LiveLimits` settings.

## How does the shop supply its own rules?

The worker writes the quote. The critic checks the currency. The verifier
compares the amount with the shop's policy. Here the worker starts with a
deliberately incorrect quote so you can see how a correction reaches it.

```python
from originmind import Orchestrator

team = Orchestrator(max_revisions=1)
total = 50

def worker(task, previous, feedback):
    if not feedback:
        return "$5"
    return "$0" if total >= 50 else "$5"

def critic(task, draft):
    return () if draft.startswith("$") else ("Include the currency.",)

def verifier(task, draft):
    expected = "$5" if total < 50 else "$0"
    return () if draft == expected else ("Shipping is free from $50.",)

quote = team.review("Quote shipping", worker=worker, critic=critic, verifier=verifier)
if quote.verified_answer is not None:
    print(quote.verified_answer)
else:
    print(quote.status, quote.attempts)
```

The first call gives the worker an empty previous draft and an empty
feedback tuple. Both checks run on every draft. Each returns a list or
tuple of issues. An empty collection means approval. On a retry, the worker
receives the last draft and both sets of issues in order.

| Draft | Critic | Verifier | What the shop receives |
| --- | --- | --- | --- |
| `$5` | Currency present | Wrong at $50 | Feedback for the worker |
| `$0` | Currency present | Matches policy | An accepted quote |

If the worker repeats a rejected draft, the status is `stalled`. Exhausting
the allowed retries gives `revision limit`. Both leave `answer` empty
(`None`). Try the [runnable example](../examples/review.py) with totals
of 49, 50 and 51. Only the middle case should need a retry.

## Which call fits my task?

| Python call | What it does | Related command |
| --- | --- | --- |
| `team.generate("Quote shipping", provider="openai")` | Requests a paid, unchecked draft | [Live SDK only](44-providers.md) |
| `team.compare_providers()` | Checks three reference answers and three near misses offline | `originmind providers` |
| `team.plan("Verify API contract then Test API")` | Shows dependencies and routes without execution | `originmind plan ... --json` |
| `team.run("Verify API contract")` | Runs a supported demonstration and returns the last answer | `originmind plan ... --run` |
| `team.review(...)` | Runs your own worker, critic and verifier | Python callbacks |
| `team.hint("Press J twice to jump.")` | Chooses a strategy and explains the decision | `originmind run --draft ... --trace` |
| `team.project(path)` | Inspects a Python project without running it | `originmind project PATH` |
| `team.reliability()` | Compares three policies on 64 labelled hints | `originmind reliability --json` |

The built-in planner knows portfolio tasks such as `Plan introduction and contact`,
plus `Verify API contract`, `Test API` and `Repair client extractor`.
Use `then` for dependencies and `alongside` for independent steps. The runner
executes the validated steps in order and stops on the first failure.
Unknown requests return `needs clarification` and a question in
`details["question"]`. Use `review` for tasks from your own domain.

## Can I trust every returned answer?

```python
from originmind import Orchestrator

team = Orchestrator()
for draft in ("Press J to jump.", "Press J twice to jump."):
    result = team.hint(draft)
    print(result.details["plan"]["strategy"], result.answer, result.verified)
```

Both calls deliver “Press J to jump.” Strategy A keeps the first draft
without a final check. Strategy D checks the second draft, rewrites it
and checks again. With `max_steps=1`, the second request returns `blocked`
and no answer. Use `adaptive=True` to try the [confidence policy](39-confidence.md).

Every call returns a `Result`. Use `status` to decide what happened.
`verified` is `True` when the relevant checks passed, `False` for failed
checks and `None` when verification is absent or incomplete. For a plan
that mixes a portfolio brief and a checked contract, it stays `None`.
A successful benchmark describes the bundled examples only.

## Which fields can my application rely on?

`result.answer` can contain an unchecked draft. Use `result.verified_answer`
when you need a checked answer. It returns `None` unless verification
passed and the workflow supplied an answer. A verified patch still needs
human review.

For a review, unpack `first, last = quote.attempts` in the $50 example.
The first attempt has a draft of `$5` and a failure from the verifier.
The last has a draft of `$0` and `last.accepted` is true. Each `Attempt`
separates `criticism` from `failures`. Other workflows and provider errors
return an empty tuple. Check the status before indexing a history.

`to_dict()` keeps six fields across workflows. The two convenience
properties above do not duplicate data in saved results.

| Field | What it tells you |
| --- | --- |
| `status` | How the workflow stopped |
| `verified` | Whether an independent check passed, failed or was absent |
| `answer` | The returned text, if available |
| `patch` | A proposed diff, empty when none was produced |
| `details` | Evidence specific to the workflow, including the original review attempts |
| `metrics` | Time, stage counts and model usage |

Calls to an external service inside your own callbacks are your
responsibility and their usage is outside this accounting.
`result.to_dict()` returns a separate copy for `json.dumps`. It can contain
drafts, feedback and source code. Review it before logging or sharing.

## How do I check a change in a real checkout?

Suppose your project has a `shipping.py` with one `> 50` condition
and a test for the exact threshold. First inspect the proposed operation.

```python
from originmind import Edit, Orchestrator

team = Orchestrator()
change = Edit("shipping.py", "> 50", ">= 50")
preview = team.project("./shop", edits=[change])
print(preview.status, preview.details["plan"])
```

Only run tests on a project you trust. Test code runs with your account's
permissions. A temporary copy protects the original files from the editor,
but it cannot isolate arbitrary test code from your computer.

```python
checked = team.project("./shop", edits=[change], run_tests=True, timeout=30)
if checked.status == "review":
    print(checked.patch)
else:
    print(checked.status)
```

The runner checks the baseline, tries the change in a copy, then confirms
the result in a fresh copy. Review the diff yourself. The SDK never applies
it to the checkout. You can also supply `fix="shipping.py:fee"` in place
of `edits` to try boundary changes after a failing test. See the
[project runner](21-projects.md) for the supported layout and limits.

## What should a host application handle?

- Configure 1–3 workers and 0–2 revisions. The revision limit applies to
  your review loop and each built-in API repair stage. Hint routing has its
  own 1–5 step budget. Plans allow 1–6 steps.
- `Orchestrator(static_only=True)` blocks the API runtime demos, project
  test runs and `reliability(projects=True)`. Your Python callbacks still
  run and must be trusted.
- Invalid settings and malformed feedback raise `ValueError` or `TypeError`.
  Callback exceptions propagate so the application can handle them.
- Calls are synchronous. In an async service, use
  `await asyncio.to_thread(team.run, "Plan introduction and contact")`
  to keep the event loop available.
