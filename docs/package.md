# OriginMind

How can you tell whether a second agent actually improves an answer?
OriginMind is a Python toolkit for experimenting with planning, independent
review and test-driven repair. Its default workflows run offline using the
Python standard library.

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
    originmind unseen --pairs
    originmind live-routing --case map-repeat
    originmind project-routing --case checkout
    originmind --metrics project-routing --case checkout
    originmind capacity --brief interface --budget tight
    originmind plan "Verify API contract then test API"
    originmind --help

You can also use `python -m originmind`. Live OpenAI options are optional,
use your own API key and may incur charges. Only run project tests on
trusted code. Temporary copies do not isolate code from your user account.

[Field Guide](https://github.com/rehanhsn/OriginMind-ORCH/blob/main/docs/README.md)
· [Source code](https://github.com/rehanhsn/OriginMind-ORCH)
