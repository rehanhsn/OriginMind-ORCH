# Did more review actually help?

    python -m app reliability --projects --check
    python -m app reliability --max-steps 1 --json

The first command checks 64 hints and six built-in projects. The second
shows which hints are blocked under a one-step budget. Add `--check` to
exit with status 1 if an adaptive result is wrong, withheld or blocked.

## Did the hints improve?

| Rule | Correct | Valid kept | Invalid kept | Unneeded rewrites | Exact checks¹ | Steps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v0.4.0 templates | 64/64 | 24/32 | 0/32 | 8 | 9 | 162 |
| Meaning | 64/64 | 31/32 | 0/32 | 1 | 8 | 146 |
| Adaptive at 80% | 64/64 | 31/32 | 0/32 | 1 | 33 | 196 |

¹ Counts routes that invoked the strict verifier, including those with a
recheck, once per draft. These are regression examples. The baseline
replays the earlier template policy on the same inputs. All three use
the current grading policy. The semantic route needed the fewest steps.
See [confidence](39-confidence.md) for the calibration errors.

The JSON includes measured elapsed milliseconds per policy, case outcomes
and step counts. Offline runs use zero model requests, tokens and API
dollars. Use `--metrics-json` before the command for end-to-end timing.
Elapsed times vary by machine and system load.

## What happened on code?

The normal router verified five of six built-in projects. Challenging the
[partial-box calculation](40-recovery.md) raised that to six. The comparison
ran 30 suites including shared results, up from 22 without the challenges.

The optional field run uses copies of real Python modules from five
independent published projects. Each task changes a different function or
property. The evaluator supplies one candidate that restores the original
source. The visible test, challenge and final grade use different inputs.

| Library | Visible tests alone, verified afterward | With challenge | Cosmetic edits blocked |
| --- | ---: | ---: | ---: |
| [Boltons](https://pypi.org/project/boltons/25.0.0/) | 4/10 | 10/10 | 10/10 |
| [Inflection](https://pypi.org/project/inflection/0.5.1/) | 5/10 | 10/10 | 10/10 |
| [More Itertools](https://pypi.org/project/more-itertools/10.6.0/) | 1/10 | 10/10 | 10/10 |
| [Packaging](https://pypi.org/project/packaging/24.2/) | 0/10 | 10/10 | 10/10 |
| [Toolz](https://pypi.org/project/toolz/1.0.0/) | 4/10 | 10/10 | 10/10 |

Both runs verified 14/50 with the original route and 50/50 with the
challenge. The second run also blocked 50/50 cosmetic edits. This
measures detection of seeded faults and acceptance of supplied repairs.
The intentionally sparse visible tests favor additional checks. These
are neither historical upstream bugs nor complete upstream test suites.
The numbers cannot predict success on an arbitrary repository.

## How can I repeat the field run?

From a source checkout with Python 3.13, use an empty wheel directory.
The first command downloads five pinned wheels without installing them.
The second reads only the selected modules after checking their hashes.
Review the [task definitions](../tools/field_cases.py) first. As with
other project tests, only execute code you trust.

    python -m pip download --only-binary=:all: --no-deps --require-hashes -r tools/field-requirements.txt -d field-wheels
    python tools/field_checks.py field-wheels --run --controls --json

The report goes to standard output and progress goes to standard error.
The control substitutes a whitespace-only change. The run fails if any
control escapes rejection or a proposed restoration fails final grading.
No third-party source files are bundled in OriginMind.

[Previous ← Recovery](40-recovery.md) · [Field Guide](README.md) · [Roadmap](roadmap.md)
