# What survived a second check?

Run these examples from a trusted checkout with Python 3.10+. They use scripted proposals, local files and a loopback HTTP server. No paid models or production data were involved.

| Question | Command | Observed result |
| --- | --- | --- |
| Can an independent case expose a shipping bug? | `python -m app example repair` | Both proposals passed the original tests. Only the second counted three boxes for 13 items at six per box and passed all six checks. |
| Does the proposed formula work on other orders? | `python tools/check_shipping.py` | All 505 combinations of 0–100 items and five capacities matched a separate integer calculation. The large integer probe now matches too. |
| Does a matching API contract guarantee a working client? | `python -m app integrate --execute` | The contract passed, but three of six runtime checks failed. After correcting the SQLite sort order and JSON collection key, all six passed. |
| Can we skip redundant review? | `python -m app unseen --pairs` | The profile and router both delivered 18 correct results. The current router took 40 steps versus 72 and kept every valid draft. The v0.4.0 baseline (`--templates`) took 42 steps and rewrote one. |
| Can a synonym hide a different instruction? | `python -m app unseen --meaning` | The router kept six of seven valid drafts and sent all seven near misses to review. [One valid phrase](38-meaning.md) still caused a rewrite. |

## A limit the original tests miss

The original shipping example divided before rounding up. For 9,007,199,254,740,993 items at one item per box and a unit rate, floating-point division returned 9,007,199,254,740,992, one unit short ([issue 49](https://github.com/rehanhsn/OriginMind-ORCH/issues/49)). For integer orders and capacities, the corrected formula uses the whole-box quotient and adds one box if the remainder is nonzero. The regression test includes both a very large partial box and an exact multiple. The script reports the extreme input separately from the 505 ordinary cases and fails if the observed fee differs from the expected integer. Do not treat a passing demo as a guarantee for accounting software.

## What to try next

Supply two realistic drafts that differ by one requirement. Record the expected decisions **before** running the experiment. Keep both outcomes, including failures. Report how you selected them in [an issue](https://github.com/rehanhsn/OriginMind-ORCH/issues/new?template=experiment.yml). The existing cases are controlled exercises, so outside replication matters.
