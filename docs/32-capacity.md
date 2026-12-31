# Where did the spare slots go?

A portfolio needs an introduction, project cards and keyboard navigation.
The content designer can write the introduction alone. The interface
designer could ask a layout designer and an accessibility reviewer for help.
Five agents and seven calls are enough. Why do the specialists sometimes
stay home?

    python -m app capacity --brief interface --budget tight

With v0.3.0 or newer installed, run `originmind capacity --brief interface --budget tight`. The
experiment is offline and uses no saved project or model credentials.

## Follow the budget

The coordinator and two designers take three agent slots. Their three
decisions and the coordinator's final synthesis reserve four calls.
That leaves two slots and three calls. A pair of specialists needs both
slots, two decisions and one more synthesis by their lead.

| Policy | Allocation of the remaining resources | Agents used | Calls used |
| --- | --- | ---: | ---: |
| Serial | The content designer leaves all the spare resources for the interface designer. | 5 | 7 |
| Even | Each designer gets one slot. Content gets two calls and interface gets one. Neither can start a pair. | 3 | 4 |
| Planned | Reserve both slots and all three calls for the two-topic interface branch. | 5 | 7 |

The **even** policy is the existing parallel default. **Planned** is an
experiment. It counts topics in each assignment before launching siblings.
It reserves complete teams in assignment order while both limits allow,
including the call to combine each team's work. Leftovers follow the usual
even split. The scheduler still validates every decision. Reservations
cannot raise the limits or compel a lead to delegate. A wrong prediction
can leave useful capacity in the wrong place.

A **stranded pair** means a lead with two topics answered directly while
the team ended with at least two unused slots and three unused calls.
Count only as many missing pairs as those leftovers could fund together.
A simple brief can leave most of its budget unused without missing a
single opportunity. This measure is specific to these two-level teams.

## Compare the same inputs

    python -m app capacity
    python -m app capacity --json
    python -m app capacity --brief both --budget remainder --workers 4

Each brief goes through each budget once. `simple` gives both leads a
single topic. `content` and `interface` give just the named lead two
topics. `both` gives each lead two. The seven budgets below are written
as agent slots followed by total calls.

| Budget | Slots / calls | Question |
| --- | --- | --- |
| `small` | 4 / 6 | What if even the whole remainder cannot fund a pair? |
| `tight` | 5 / 7 | Can the team fund exactly one pair? |
| `agents` | 5 / 10 | Are extra calls useful when slots are scarce? |
| `calls` | 7 / 7 | Are extra slots useful when calls are scarce? |
| `remainder` | 6 / 9 | Which branch gets the odd slot and call? |
| `full` | 7 / 10 | Can both leads delegate? |
| `default` | 8 / 12 | What happens with the normal limits? |

These are totals across 28 brief and budget combinations. The two
parallel policies each use a limit of two workers by default.

| Policy | Expected answers | Same work as serial | Agents | Calls | Specialists | Free slots | Free calls | Stranded pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Serial | 28 | 28 | 124 | 172 | 40 | 44 | 72 | 0 |
| Even | 28 | 18 | 104 | 142 | 20 | 64 | 102 | 10 |
| Planned | 28 | 28 | 124 | 172 | 40 | 44 | 72 | 0 |

The planned split restored 10 pairs at a cost of 30 more calls. All
three policies returned the same expected text because the offline leads
can supply the same tips themselves. The answer check compares the
assembled text with the requested topic entries. It measures completeness
and order. It cannot tell whether a human would prefer a specialist's work.
Keep the even split if the goal here is the same answer with fewer calls.
Use planned allocation to study how to preserve specialist participation.

## Compare the same work

    python -m app capacity --brief interface --budget tight --delay-ms 50

A worker limit controls concurrent calls. Raising it cannot unlock a
branch's reserved slots. The report checks roles, objectives, calls and
the ordered assignment tree against serial execution. IDs and completion
order do not matter. JSON includes each branch's predicted need,
available child capacity, actual specialists and the final answer.

A positive delay adds simulated waiting per call and takes the median of
three runs per policy. Repetitions count as one task. The report gives a
time difference only for matching work with correct output. In one local
run serial took about 355 ms, planned took 259 ms and even took 157 ms.
Only the first two performed the same seven calls. The even split made
four calls. These timings illustrate scheduling with artificial waits
and do not predict live model latency.

[Experiment](../app/capacity.py) · [Scheduler](../app/delegation.py) · [Tests](../tests/test_capacity.py)

---

[Previous ← When does a critic help?](31-review.md) | [Field Guide](README.md) | [Next → Who should check a hint the team has never seen?](33-unseen.md)
