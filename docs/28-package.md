# From checkout to package

Can someone run the repair lesson from an empty folder without cloning the
repository? The wheel gives us a way to test that.

## Try the published package

In a Python 3.10+ virtual environment, run these commands from an empty folder.

    python -m pip install originmind==0.5.0
    python -m originmind doctor
    python -m originmind example repair

The first command downloads the [published package](https://pypi.org/project/originmind/0.5.0/).
The next two run offline. To test your own checkout, use a separate environment below.

## Install a local build

To check your own copy of v0.5.0, [build the files](#build-and-check-the-files)
first. From the repository root, create a fresh environment with Python 3.10+.
In Windows PowerShell, run

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --no-index .\dist\v0.5.0\originmind-0.5.0-py3-none-any.whl
    .\.venv\Scripts\originmind.exe --version
    .\.venv\Scripts\originmind.exe example repair

On macOS or Linux, use

    python3 -m venv .venv
    .venv/bin/python -m pip install --no-index dist/v0.5.0/originmind-0.5.0-py3-none-any.whl
    .venv/bin/originmind --version
    .venv/bin/originmind example repair

If you have the source checkout alone, install it with
`python -m pip install .` using the Python interpreter from your environment.
Building from source may download build tools. The installed application
has no third-party runtime dependencies. No API key is needed for the
examples. A local build does not publish a release to PyPI.

## Compare the two ways to run it

With the environment activated, use the command on the right from any
directory. You can replace `originmind` with `python -m originmind`.

| In the checkout | After installation |
| --- | --- |
| `python -m examples.repair` | `originmind example repair` |
| `python -m app.benchmark --case extra-step-F` | `originmind benchmark --case extra-step-F` |
| `python -m app.plan "Verify API contract"` | `originmind plan "Verify API contract"` |
| `python -m app.route "Plan introduction and contact"` | `originmind run "Plan introduction and contact"` |
| `python -m app.project .` | `originmind project .` |

Try `originmind --help` for all commands and `originmind example --help`
for all eight examples. The router accepts the same supported tasks as
before. `project .` inspects the current directory. Only add `--run` for
trusted projects since their tests run with your permissions.

## What goes into each file?

- **Wheel** (`.whl`). The installer copies the Python modules and data
  files into the environment and creates the `originmind` command.
- **Source distribution** (`.tar.gz`). A developer or installer can use
  the source tree, tests and build instructions to build another wheel.

[pyproject.toml](../pyproject.toml) maps `app/` to `originmind` and
`examples/` to `originmind.examples`. Relative imports let those modules
find each other without installing generic top-level packages called
`app` or `examples`. The [command dispatcher](../app/cli.py) forwards
arguments to the existing workflows. The version lives in
[one place](../app/__init__.py).

Both formats include the routing profile and the five example JSON files.
The wheel excludes the development tests and website. Neither archive
should contain credentials, local databases or workspace history.

## Where do results go?

The [path settings](../app/paths.py) separate read-only bundled resources
from files a user can change.

| Data | Checkout | Installed package |
| --- | --- | --- |
| Saved projects, recovery history and usage ledger | Repository `.originmind/` | User home `.originmind/` |
| Optional local key file | Repository `.env.local` | User home `.originmind/.env.local` |
| Routing profile after a refresh | `app/routing_profile.json` | User home `.originmind/routing_profile.json` |

Set `ORIGINMIND_HOME` before starting a command to choose another data
directory. Use an absolute path. The installed package also looks there
for its optional key file. The checkout keeps its original key location.
The `OPENAI_API_KEY` environment variable takes priority. Installing a wheel
does not copy keys or migrate old history. Each data directory has its own
local usage ledger. Optional live commands may incur charges.

## Build and check the files

In a development environment at the repository root, run

    python -m pip install build twine
    python -m build --outdir dist/v0.5.0
    python -m twine check --strict dist/v0.5.0/*
    python tools/check_release.py --dist dist/v0.5.0 --tag v0.5.0

The last command checks the version and contents locally. It creates no tag
and uploads nothing. Keep older builds outside this version’s folder.

The build creates a source archive and builds the wheel from that archive.
This helps catch files accidentally left out of the source distribution.
Use a different fresh environment for each file. Install the wheel as above
or use `python -m pip install dist/v0.5.0/originmind-0.5.0.tar.gz` for the source
archive. With the chosen environment's Python, run

    python -m pip check
    python -I tools/check_install.py

The [installation check](../tools/check_install.py) runs in a temporary
working directory, removes the inherited API key from its test commands,
uses temporary storage and exercises the installed command, example files,
router, project history and recovery checkpoint. Run `python -m unittest -q`
in the source tree for the full offline suite.

---

[Previous ← Fix the code, keep the tests](27-repair.md) | [Field Guide](README.md) | [Next → First public release](29-release.md)
