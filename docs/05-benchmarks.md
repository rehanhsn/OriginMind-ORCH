# Phase 5 | When does a second opinion help?

Phase 4 asked whether a critic could spot a mistake. Phase 5 measures the
answer a user would receive after the writer acts on that review. A critic
can catch an error and still suggest a bad fix. It can also waste a rewrite
on a good answer.

## Start with one example

    python -m app.benchmark --case extra-step-F

The goal is to explain how to mark a target with F. Every strategy starts
with **Press F twice to mark target.** The extra instruction is unsupported.

| Strategy | What it checks | What the user gets |
| --- | --- | --- |
| A · Worker | Submit the first draft | Press F twice to mark target. |
| B · Self-review | The scripted author finds F, the action and a valid length | Press F twice to mark target. |
| C · Independent critic | The Phase 4 critic misses “twice” | Press F twice to mark target. |
| D · Critic + checks | The exact format check requests a rewrite and checks it again | Press F to mark target. |

Now try `python -m app.benchmark --case reversed-G`. “To drop item, press G.”
communicates the correct instruction. C and D still request a rewrite.
Changing the wording meets the product's formatting rule but adds no
information. This is why the benchmark measures meaning and format separately.

## Run all four strategies

    python -m app.benchmark
    python -m app.benchmark --json
    python -m unittest -v

These commands run offline. JSON includes goals, drafts, feedback, outcomes,
timings, token counts and estimated cost for every strategy and case.
For a local copy in PowerShell, use
`python -m app.benchmark --json | Set-Content -Encoding utf8 benchmark-results.json`.

### What stays the same?

- [benchmark_cases.py](../app/benchmark_cases.py) pairs five keys with twelve actions.
  Each of the 60 distinct goals has a scripted first draft. Four patterns are
  valid and eight contain a deliberate fault, so 20 drafts start correct and
  40 start flawed. This is a controlled stress test. The error rate was
  chosen for the exercise.
- [benchmark.py](../app/benchmark.py) gives all four strategies the same first draft.
  All reviewers get the same goal. The evaluator keeps the answer labels.
  C and D share the same independent review. Only D receives verifier feedback.
- Each strategy can use at most one review and one rewrite. A always stops
  immediately. B and C deliver the rewrite without a second review. D runs
  its local check again and withholds a failing rewrite. The normal
  [team](../app/team.py) command keeps its longer Phase 4 review loop.
- All offline rewrites use the same scripted writer. It knows the two
  acceptable templates and chooses an alternative that fits. It reacts
  to the decision to revise and cannot interpret individual suggestions.
  This isolates which drafts each strategy sends back.

### What changed in our offline run?

| Strategy | Successful deliveries | Exact format | Errors fixed | Bad drafts approved | Rewrites | Already correct before rewrite |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 20/60 (33.3%) | 10 | 0 | No review | 0 | 0 |
| B | 40/60 (66.7%) | 30 | 20 | 20 | 20 | 0 |
| C | 55/60 (91.7%) | 50 | 35 | 5 | 40 | 5 |
| D | 60/60 (100%) | 60 | 40 | 0 | 50 | 10 |

Adding checks to C fixed five additional errors and triggered ten extra
rewrites. Five of those rewrites only changed the format. There were no
regressions or withheld answers in this run. The verifier and the scripted
writer share two templates, which makes this a favorable setting for D.
To find out how much the critic contributes to D, we would also need a
worker with verification alone.

## How to read the measurements

1. **Success** means an answer was delivered and passed the independent
   grading policy. Each case labels the first draft. New answers must meet
   the length limit and match one of four known wordings, including two
   paraphrases. This finite rule can miss other valid English. The stricter
   format column uses the two product templates for every strategy.
2. **False approval** means a reviewer let a bad draft through without a
   rewrite. A has no review decision. **Unneeded** counts rewrite attempts
   on drafts already correct by the meaning rubric. **Regression** means a
   good first draft stopped yielding a successful delivery. Withheld answers
   stay in the denominator.
3. **Timing** sums the operations each strategy would need on its own.
   It excludes grading. Offline A replays a stored answer and has zero
   measured generation time. We take the median of five timing runs per
   offline case, then report the median and 95th percentile across cases.
   Repeating a deterministic fixture does not create more independent tasks.
4. **Cost per success** divides all estimated spend, including failures, by
   successful deliveries. It is undefined when none succeed. The JSON
   summaries use USD and milliseconds. Individual work records use integer
   billionths of USD and nanoseconds. Offline token counts and API costs are zero.

## One live comparison

    python -m app.benchmark --live

This optional command uses the [Phase 3 credentials and budget](03-models.md)
and can incur charges. It selects the tight length limit in `too-long-F`,
then asks GPT-6 Luna to write a fresh hint. The offline first draft and
its label never enter the request. Use `--live --case reversed-G` to select
a different goal. It still generates a fresh answer.

In our live sample the writer returned **F: switch view** in exactly
14 characters. Everyone accepted it. No rewrite was needed.

| Strategy | Standalone time | Requests | Input tokens | Output tokens | Estimated USD per success |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 1.56 s | 1 | 104 | 87 | $0.0000539 |
| B | 4.03 s | 2 | 315 | 216 | $0.0001395 |
| C | 2.57 s | 2 | 335 | 104 | $0.0000855 |
| D | 2.57 s | 2 | 335 | 104 | $0.0000855 |

The shared run used **three requests, 546 input tokens, 233 output tokens
and an estimated $0.0001711**. Adding the four rows would count the writer
four times and the independent critic twice. Use `actual_usage` in live JSON
for the shared totals. Timing and cost for one hint cannot predict a month's
workload or establish a general winner.

### Why only three requests?

The first request generates one draft. B reuses the author's instructions
in a new request to check that draft. C uses a fresh reviewer prompt and
shares the result with D. Both use the same underlying model with different
roles. D also invokes the local verifier. Up to three distinct sets of
feedback can trigger rewrites. Identical feedback reuses one writer response.
All requests share one meter and the six-request cap. A failed API run
reports usage and exits with code 3 without ranking incomplete results.

[test_benchmark.py](../tests/test_benchmark.py) covers the failure cases, including a
mistaken suggestion that spoils a correct answer, a verifier veto, and an
incomplete API response. Its network calls are simulated.
