# Can a corrected answer still fail a release check?

Imagine a reader follows the Field Guide and installs v0.4.0. The package
page recommends v0.5.0. The latest published version is v0.6.0.
Which version belongs in the guide?

For this project, use the first published release in the
[changelog](../CHANGELOG.md). A development build can have new features
that a reader cannot install from PyPI yet.

## Where does the SDK fit?

[Release Check](../integrations/release-check/README.md) is a separate
Python application. It reads our repository README, Field Guide index,
packaging lesson and HTML package page. It imports `Orchestrator` from the
installed `originmind` distribution. The SDK knows nothing about the
changelog format or the files on our website.

| Step | What the application supplies | What OriginMind does |
| --- | --- | --- |
| Draft | A line from the guide | Passes it to two independent checks |
| Critic | The required command format | Collects any formatting issues |
| Verifier | The version from the release heading | Can reject a well-formed command |
| Retry | A replacement using the published version | Checks the replacement with both roles |
| Decision | The original line on disk | Returns the final answer and the history |

The application makes the final CI decision. Here is the important part
of [the implementation](../integrations/release-check/release_check.py).

```python
from originmind import Orchestrator

team = Orchestrator(max_revisions=1, static_only=True)
result = team.review(
    "Check the install command for originmind",
    worker=worker, critic=critic, verifier=verifier,
)
history = result.attempts
passed = (result.status == "accepted" and bool(history)
          and history[0].accepted and history[-1].accepted
          and original == history[0].draft == history[-1].draft == result.verified_answer)
```

The callbacks above are local functions in `review()`. The app uses
`result.attempts[0]` to explain the original criticism and verification
failures. Missing history or a different starting draft fails the check.
Only a verified answer matching the last approved draft can become a
suggestion. Both installed formats exercise this [client contract](../integrations/release-check/tests/test_release_check.py).

## What happens when the guide is out of date?

Suppose v0.5.0 is the newest published release. The critic accepts
`python -m pip install originmind==0.4.0` because the format is right.
The verifier rejects the version. On the second attempt, the worker
supplies v0.5.0 and both checks approve.

The SDK has verified a **suggestion**. The reader still sees v0.4.0.
Release Check reports the file and line, suggests the corrected command
and exits with code 1. It never edits the guide or executes a command it reads.

## How do I try this without changing the guide?

From the repository root, use a fresh environment and a temporary copy.

```sh
python -m pip install . ./integrations/release-check
release-check --package originmind README.md docs/README.md docs/28-package.md package.html
```

To reproduce a failure, run this Python snippet in that environment.

```python
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    guide = Path(folder) / "guide.md"
    guide.write_text("python -m pip install originmind==0.0.0\n", encoding="utf-8")
    result = subprocess.run([sys.executable, "-I", "-m", "release_check",
                             "--package", "originmind", "--json", str(guide)])
    assert result.returncode == 1
```

## Why install the SDK twice in CI?

The [package workflow](../.github/workflows/checks.yml) builds a wheel and
a source archive. It installs each in a fresh environment, then installs
the client without letting pip replace the SDK. It checks dependencies,
runs the client tests in isolated Python mode and runs the installed
command on all four documents. A missing import in either distribution can
now block a release even when checkout tests pass.

This check measures agreement with the local changelog. The separate
[publication checks](../tools/check_index.py) verify the package indexes.
