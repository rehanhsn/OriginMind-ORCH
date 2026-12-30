# What did this run cost?

Four strategies use the same draft. Should you count the writer four
times? Try a comparison from the current checkout.

    python -m app --metrics project-routing --case checkout
    python -m app --metrics unseen --case map-repeat --max-steps 3

Both commands work offline. The first runs real Python tests. The second
skips strategy D because its step limit exceeds the budget. Look for A,
B and C in the timings. A blocked strategy has no execution time to report.

## Where did the time go?

The [timer](../app/metrics.py) uses a monotonic clock. It starts before
loading the chosen command and stops when the command returns or raises an
error. It includes waiting for tests or model replies. Python startup,
top-level argument parsing and printing the metrics fall outside it.

| Read this field | To answer this question |
| --- | --- |
| `elapsed_ms` | How long did the whole command take in milliseconds? |
| `stages` | How many times did each measured operation run, and how long did those calls take in total? |
| `roles` | Which model roles used tokens or still have outstanding reservations? |
| `settled_request_ms` | How much time did confirmed requests spend between reservation and settlement, summed across calls? |

For checkout, count one baseline, three patch trials and one final grade.
Several strategies reuse those results. The timer records each actual
suite once. With `run --plan`, only routing appears. With `run --trace`,
a completed hint also has execution time.

Timing an entire command captures work outside these stages, including
imports. Two parallel requests may each take a second while the user
waits about one second. Adding the two durations would overstate that wait.
Repeat the same command under similar conditions before comparing speeds.

## How do tokens become dollars?

The [meter](../app/usage.py) uses counts returned with the model response.
Cached reads and writes are already part of input. Output includes reasoning
tokens. Add input and output once to get the confirmed token total.

Imagine the response reports 100 input tokens, including 30 cache reads
and 10 cache writes, plus 20 output tokens. Using the project's configured
rates, the calculation for this **simulated** request is

| Category | Tokens | USD per million in the estimator | Estimated USD |
| --- | ---: | ---: | ---: |
| Ordinary input | 60 | 0.10 | 0.00000600 |
| Cached input | 30 | 0.01 | 0.00000030 |
| Cache writes | 10 | 0.125 | 0.00000125 |
| Output | 20 | 0.50 | 0.00001000 |
| **Total** | **120** | | **0.00001755** |

The meter adds integer billionths of a dollar before converting to USD.
Treat `estimated_usd` as a local estimate. The provider's billing records
determine the actual charge. The report covers calls through OriginMind's
meter. It cannot account for services contacted independently by project
code, local electricity or hosting.

## What if a request fails?

The meter reserves $0.001 before a request. If usage arrives, the meter
replaces that reservation with the estimate, even if the answer later
fails validation. If usage is missing, `unconfirmed_calls` increases and
the amount stays in `reserved_usd`. The actual cost of that call is unknown.
See [budget limits](03-models.md) for how this affects future runs.

The [offline tests](../tests/test_metrics.py) simulate three requests
shared by four strategies. Each request consumes 100 ordinary input and
20 output tokens. The strategy rows count seven uses of that work. The
command reports three requests, 360 tokens and $0.000060 estimated.
Adding the strategy rows would count the same draft repeatedly.

    python -m unittest -q tests.test_metrics

## Can I keep the original output?

    python -m app --metrics-json project-routing --case checkout --json

The command keeps its result on standard output. The last line on standard
error contains the metrics as JSON. Earlier lines can include diagnostics.
The metrics omit command arguments, project paths, prompts, responses and
credentials. The flag does not enable model access or create a new ledger.

[Timer](../app/metrics.py) · [Accounting](../app/usage.py) · [Tests](../tests/test_metrics.py)

---

[Previous ← Which repair should run first?](35-project-routing.md) | [Field Guide](README.md) | [Next → When is a model worth asking for a second opinion?](37-live-routing.md)
