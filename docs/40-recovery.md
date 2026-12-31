# What if a passing project still has a bug?

The shipping calculator divides units by capacity and drops the remainder.
Twelve items in boxes of six cost the right amount. What about seven?

    python -m app project-routing --case rounding --adaptive
    python -m app project-routing --case rounding --adaptive --attempts 1 --json

## Which checks can change a decision?

1. **Visible tests** cover a full order and an invalid capacity. Both pass.
   The original router keeps the code.
2. **Challenge** asks for the box count for seven items. It observes one
   instead of two. The recovery loop tries the proposed change to
   `packing.py` in a fresh copy and reruns the original tests alongside
   the challenge.
3. **Final grade** checks the fee for 13 items. The agent cannot read
   this test while choosing edits. Its verdict can record a miss but
   cannot trigger a retry.

With one attempt, checking the original decision uses the entire allowance.
The adaptive result is blocked. Two attempts suffice for this case.
The comparison itself returns successfully even if one policy is blocked.
Use `python -m app reliability --projects --check` to require every
adaptive result to pass.

## How do I compare edits in my project?

Only run trusted code. The temporary copy runs with your permissions.
Start with a checkout where the proposed text occurs exactly once.

    python -m app project-routing --project shop --edit shipping.py "> 50" ">= 50" --challenge boundary.py --holdout grading.py --attempts 4 --timeout 30 --deadline 180 --run --json

Put both unittest files outside the project. Supply different cases in
each. The tool checks the paths and rejects identical test files. You are
responsible for keeping their assertions independent. The tool only tests
proposals. It leaves your working files untouched.

Supply one edit per source file, up to four files. The loop checks the
router's choice first, then tries unused combinations in order of size.
Failed visible trials are excluded. It cannot invent missing patches,
change tests or accept a changed test inventory. An empty or skipped
challenge stops the comparison. `--attempts` limits challenge runs,
`--timeout` bounds a suite and `--deadline` limits time across the
project's comparison. No API key is required.

[Previous ← Confidence](39-confidence.md) · [Field Guide](README.md) · [Next → Reliability](41-reliability.md)
