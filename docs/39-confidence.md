# When should the router trust a draft?

“Use S to store the document.” and “Use S twice to store the document.”
differ by one word. How much evidence supports keeping each instruction?

    python -m app run --key S --action "save document" --draft "Use S to store the document." --adaptive --trace
    python -m app run --key S --action "save document" --draft "Use S twice to store the document." --adaptive --trace

## What does the percentage describe?

The question is whether the **original draft can be kept**. The
[calibration examples](../app/confidence.py) have 35 scripted labels,
separate from the training and evaluation goals. Group them by standard
form, familiar pattern, equivalent action or unrecognized wording. Count
the valid drafts in each group. Add one success and one failure before
dividing to avoid assigning certainty from a few examples.

| Draft | Valid examples | Estimate | Decision at 80% |
| --- | ---: | ---: | --- |
| Store the document | 5/5 | 6/7 ≈ 86% | Keep the draft |
| Store the document twice | 5/20 | 6/22 ≈ 27% | Critic and exact verification |

The second percentage describes **all unrecognized wording**. It says
little about the specific word “twice.” The router always escalates
unrecognized wording and groups with fewer than five examples. Setting a
low threshold cannot make an unfamiliar instruction pass unchecked.

## What if there is only time for one step?

Add `--max-steps 1` to the second command. The router stops with exit
code 2 before work starts. A full review can take five steps, including
the draft and final recheck. It cannot silently choose a cheaper review.

Replace `--adaptive` with `--min-confidence 0.9` to raise the threshold.
The first draft now goes to review too. Across 64 drafts this changed
unnecessary rewrites from 1 to 24 without improving final accuracy.
Adaptive review stays opt-in. The default keeps the semantic router.

## How good are the estimates?

Run `python -m app reliability --json` and read `calibration.groups`.
Of 33 unfamiliar drafts, only one was valid. The group predicted about
27%, far above the observed 3%. Across all groups the weighted absolute
gap was 19.4 percentage points. The mean squared probability error
(Brier score) was 0.0553. Both measures approach zero for better predictions.

These small groups share wording patterns with the exercises.
Do not use their probabilities as real-world guarantees.

[Previous ← Meaning](38-meaning.md) · [Field Guide](README.md) · [Next → Recovery](40-recovery.md)
