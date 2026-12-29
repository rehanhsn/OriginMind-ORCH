# The critical path

The [portfolio team](06-teams.md) has five agents. Two make a second call to
combine their children's work. Which of those seven calls can overlap?

## Run the experiment

    python -m app.delegate --workers 1 --delay-ms 100
    python -m app.delegate --workers 2 --delay-ms 100
    python -m app.delegate --workers 4 --delay-ms 100

Each command adds 100 ms of simulated waiting to each offline call. The example produced
the same answer and seven calls in all three runs.

| Worker limit | Peak simultaneous calls | Elapsed time in one run |
| ---: | ---: | ---: |
| 1 | 1 | 704 ms |
| 2 | 2 | 508 ms |
| 4 | 2 | 508 ms |

These are local measurements with artificial delays. They do not predict
OpenAI latency. Without the delay the small offline tasks may run faster
sequentially because creating threads takes time.

## Read the schedule

Each column below is one 100 ms interval in an ideal two-worker run.

| Agent | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Coordinator | Assign | | | | Combine |
| Content designer | | Answer | | | |
| Interface designer | | Assign | | Combine | |
| Layout designer | | | Answer | | |
| Accessibility reviewer | | | Answer | | |

The layout designer needs its assignment first. The interface designer
needs both reports before combining them. The coordinator needs that
combined answer. This chain of five dependent calls is the **critical
path**. With equal waits it sets a lower bound of 500 ms even with four
workers. There is no global clock forcing these stages. If the content
designer takes longer, the interface branch can still move ahead.

## Follow the implementation

1. [delegate.py](../app/delegate.py) accepts a worker limit from 1 to 8. One keeps
   the sequential traversal. Two or more enable parallel branches. Add `--json`
   to inspect `workers`, `peak_active`, `elapsed_ms` and the result tree.
2. In [delegation.py](../app/delegation.py), `visit` registers siblings on the
   event loop. An event loop tracks work that is ready and work that is
   waiting. Each child can run the same procedure recursively.
3. `call` takes a slot from a shared semaphore before submitting a blocking
   agent call to a thread pool. Threads let other calls make progress while
   one waits for a response. Custom providers must handle simultaneous calls.
4. `asyncio.gather` lets the parent wait without holding a worker. Otherwise
   two parents could occupy both workers while their children wait forever.
   Reports come back in assignment order even if the last child finishes first.
5. [usage.py](../app/usage.py) locks the shared meter while reserving or recording
   usage. Each network request happens outside that lock. Concurrent callers
   cannot both claim the last available request.

## How the limits interact

Worker count limits simultaneous calls. The call budget limits total calls.
For example, a 12-call budget leaves eight spare calls after reserving the
root decision, two child decisions and the final synthesis. Each child gets
four of those eight. The interface designer uses three for two specialists
and one synthesis. The content designer needs none of its spare calls.

Parallel branches also split spare agent slots. Earlier assignments receive
any remainder. Spare capacity stays with its branch, so a tight budget can
produce a different team from sequential mode. Compare the tree and call
counts before drawing conclusions about speed.

[Where did the spare slots go?](32-capacity.md) measures this effect with
the same briefs and budgets under three allocation policies.

On failure, the scheduler stops admitting new calls and waits for running
threads before returning an error. An already sent request may still cost
money. No incomplete brief is published. The optional OpenAI provider uses
the existing six-request ceiling. The delay option is offline only.

## Check the guarantees

    python -m unittest -v tests.test_parallel
    python -m unittest -q

[The tests](../tests/test_parallel.py) make two specialists wait for each other at
a barrier. Both must reach it before either can proceed. This proves overlap
without relying on a machine-specific timing threshold. Other tests exercise
reverse completion, nested teams, failed children, shared accounting and
budgets from 1 to 64 calls. The OpenAI test uses simulated responses.

---

[Field Guide](README.md) | [Next → What the team remembers](08-memory.md)
