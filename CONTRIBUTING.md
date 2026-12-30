# Your first OriginMind experiment

Start with a sentence that could fool a reviewer. You can [suggest a pair](https://github.com/rehanhsn/OriginMind-ORCH/issues/new?template=experiment.yml) without installing anything. Give us the task, a correct draft and a near miss. Use invented examples without private data.

## Make a change

Fork the repository, clone your fork and create a [short branch](docs/branches.md). Use Python 3.10+ from the checkout root. The offline examples use the standard library.

```sh
python -m app unseen --case count-valid
python -m app unseen --case count-invalid
```

Compare the text, route and step count. The first draft should stay unchanged. The second should lose “twice.” Try [a synonym](docs/34-wording.md) to see an unnecessary rewrite.

1. For a wording change, start with a failing regression test in [tests/test_wording.py](tests/test_wording.py). Include an invalid neighbor. Preserve the evaluation labels even if a rule misses a case.
2. If you change [the pairs](app/unseen_cases.py) or routing, regenerate the lab with `python tools/lab_data.py`. Inspect the changes and follow the [site checks](WEBSITE.md).
3. Run `python tools/check_site.py` and `python -m unittest -q`. Use only trusted checkouts. Some tests execute code in temporary directories.
4. Open a pull request describing one problem, your change and evidence. Include before and after output for behavior changes. Explain how the examples were chosen.

See the [conduct guidelines](CODE_OF_CONDUCT.md) and [private security reporting instructions](SECURITY.md). Keep API keys, personal data and saved project databases out of issues and commits.
