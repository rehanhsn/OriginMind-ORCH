# How do two providers handle the same tasks?

A warehouse holds 17 units. Six are already reserved. Should it fill
another order for 12? The expected answer is `HOLD`. The comparison gives
both providers the same task and checks the entire reply against that label.

## Can I test the grader for free?

Use the development checkout or install it with `python -m pip install .`.
The comparison starts in v0.6.0.dev2.

```sh
python -m originmind providers
python -m originmind providers --case stock --json
```

The default runs three reference answers and three near misses. It reads
no keys and sends no requests. Expect the reference to score 3/3 and the
near misses 0/3. Those scores describe the grader only.

| Case | Decision | Expected | Near miss |
| --- | --- | --- | --- |
| `stock` | Can 11 available units cover 12? | HOLD | FILL |
| `deadline` | Does an order at 16:00 beat a strict 16:00 cutoff? | NEXT | TODAY |
| `queue` | Which urgent ticket arrived first? | C | B |

The grader trims surrounding whitespace. It rejects extra words, changed
case and conflicting answers. These examples test a narrow output format.
They cannot establish which model works better for your own project.

## What does a live comparison cost?

Set both credentials as described in [live providers](44-providers.md).
The following command sends the built-in stock prompt once to OpenAI and
once to Anthropic. Both calls can incur charges.

```sh
python -m originmind providers --case stock --live --max-requests 2 --max-cost-usd 0.002 --json
```

Omit the case and use the default limits for all three tasks. The full
comparison plans six paid calls and requires room for $0.006 in local
reservations. A reservation is an estimate. The provider sets the bill.
The CLI disables retries. If you enable retries through the SDK, allow
capacity for all extra attempts before starting.

## Can I use the report in Python?

```python
from originmind import LiveLimits, Orchestrator

team = Orchestrator()
result = team.compare_providers(
    case="stock",
    live=False,
    limits=LiveLimits(max_requests=2, max_cost_usd=0.002),
)
print(result.status, result.details["paired"])
print(result.details["summary"])
print(result.metrics["api_calls"])
```

Only set `live=True` when you intend to pay for both calls. The runner
checks the run limits and both credentials before sending the first prompt.
It alternates which provider goes first across tasks. Each receives the
same request without seeing the other's reply. Python grades both drafts.

## What if the second provider fails?

The comparison stops. A failed or blocked run exits with code 1 and keeps
the partial report. Accuracy and mean response time include completed pairs
only. When there are no complete pairs, those fields are null. Usage still
includes every attempted call, including unmatched work, retries and
unconfirmed reservations. Mean time includes backoff for completed drafts.

`completed` means the comparison finished. Look at the scores to judge
correctness. The SDK leaves `verified` unset because this report compares
drafts and has no single answer to approve.

The [tests](../tests/test_provider_comparison.py) exercise both API adapters
with simulated responses, including a mid-pair failure. They do not claim
a live ranking.
