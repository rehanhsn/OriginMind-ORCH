# OriginMind

How can you tell whether a second agent actually improves an answer?
OriginMind is a Python toolkit for experimenting with planning, independent
review and test-driven repair. Its default workflows run offline using the
Python standard library.

## How can my Python app check an answer?

    from originmind import Orchestrator

    result = Orchestrator().hint("Press J twice to jump.")
    if result.verified_answer is not None:
        print(result.verified_answer)

The result is “Press J to jump.” Inspect `result.details` for the route and
`result.metrics` for timing. The [Python SDK guide](https://github.com/rehanhsn/OriginMind-ORCH/blob/main/docs/42-sdk.md)
shows how to use your own worker, critic and verifier.

To use a model for drafting, planning or review, follow the
[live provider guide](https://github.com/rehanhsn/OriginMind-ORCH/blob/main/docs/44-providers.md).
You choose which provider receives the task and how much the SDK may reserve.
Run `originmind providers` to [check the grader offline](https://github.com/rehanhsn/OriginMind-ORCH/blob/main/docs/45-provider-comparison.md)
before comparing two providers.

## When does extra review help?

    originmind run --draft "Maybe press J to jump." --adaptive --trace
    originmind project-routing --case rounding --adaptive
    originmind reliability --projects --check

The router estimates whether to keep a hint using small, scripted groups.
The shipping example challenges a passing calculation before the final grade.
These commands run offline. The [reliability report](https://github.com/rehanhsn/OriginMind-ORCH/blob/main/docs/41-reliability.md)
explains where the extra checks helped and where they only added work.

## Which hint needs a rewrite?

Try two drafts that differ by one word.

    originmind unseen --case count-valid
    originmind unseen --case count-invalid

The router keeps “Tap F5 once to refresh page.” Change “once” to “twice”
and the router calls a critic and a verifier. To see the steps and the
cost of running the offline comparison, try `originmind --metrics unseen --pairs`.
The [review lab](https://originmind-orch.rehanhasan-ai.workers.dev/lab)
lets you explore the same pairs in a browser.

## Check your installation

    originmind doctor
    originmind doctor ./my-project --json

The optional project path checks the test layout without running your code.
See [The test that never ran](https://github.com/rehanhsn/OriginMind-ORCH/blob/main/docs/30-discovery.md)
for a walkthrough of a missed test.

## Try a shipping repair

    originmind example repair

The first implementation rounds down and passes two shipping tests.
An independent case catches the mistake. The writer tries again, and the
verifier runs the same tests against the new code in a temporary copy.

## Explore other workflows

    originmind benchmark --case extra-step-F
    originmind compare --case never
    originmind unseen --case map-repeat
    originmind live-routing --case map-repeat
    originmind --metrics project-routing --case checkout
    originmind capacity --brief interface --budget tight
    originmind plan "Verify API contract then test API"
    originmind --help

You can also use `python -m originmind`. The commands above run offline.
Adding `--live` to `live-routing` sends one built-in hint to OpenAI and
can make up to six paid requests using your key. Only run project tests on
trusted code. Temporary copies do not isolate code from your user account.

[Field Guide](https://github.com/rehanhsn/OriginMind-ORCH/blob/main/docs/README.md)
· [Source code](https://github.com/rehanhsn/OriginMind-ORCH)
