# Try the OriginMind review lab

What if the reviewer changes a correct answer?

[Try the OriginMind review lab](https://originmind-orch.rehanhasan-ai.workers.dev/lab) in your browser. No installation or API key needed.

1. Choose **F5** and switch between **Original** and **Near miss**. Watch what happens when “once” becomes “twice.”
2. Choose **F12** and look at the original. The hint says “store the document.” This expresses the same action as “save document.” Switch to the near miss to see what happens with “discard.”
3. Try your own wording. Would you keep it or send it back for review?

The presets replay recorded Python experiments. Custom text stays in your browser and runs through the wording rules only. These are scripted examples, so we’re especially interested in cases we haven’t thought of.

**Want to help test the Python quickstart?** We’re looking for three first-time readers. Skim the README for 15 seconds, try the first command block, and [share what happened in issue #50](https://github.com/rehanhsn/OriginMind-ORCH/issues/50). If you get stuck, that’s useful feedback too. Please leave out private data, local paths and API keys.

## Check the same decision in Python

From the v0.5.0 checkout with Python 3.10+, run these commands.
With a [local build](28-package.md#install-a-local-build) installed, use `python -m originmind` in place of `python -m app`.

```sh
python -m app unseen --case count-valid
python -m app unseen --case count-invalid
python -m app unseen --case synonym-valid
```

The first F5 hint stays unchanged in one step. Its near miss takes five steps.
The F12 original takes one step. The router keeps the wording.
These are scripted regression cases. See [the wording rules](38-meaning.md)
and [contribution guide](../CONTRIBUTING.md) to suggest a new pair.
