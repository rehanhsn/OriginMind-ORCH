# Release Check

Check that installation examples point to the latest release listed in a
project's changelog. This small command-line application depends on the
installed OriginMind SDK. It has its own Python package and test suite.

## How do I run it?

In a fresh Python 3.10+ environment, run these commands from the OriginMind
repository root. The first path installs the development SDK from source.

```sh
python -m pip install . ./integrations/release-check
release-check --package originmind README.md docs/README.md docs/28-package.md package.html
python -I -m unittest discover -s integrations/release-check/tests
```

Once installed, run it in another project's directory. For example, a project
called `sample-shop` can check its own guide and site.

```sh
release-check --package sample-shop --changelog CHANGELOG.md --json README.md install.html
```

## Which formats does it check?

- Put the newest published release first. A heading such as
  `## [1.2.3](https://github.com/example/shop/releases/tag/v1.2.3)`
  supplies the expected version. Unlinked development headings are ignored.
  The tool checks the heading and tag locally. It never queries PyPI or GitHub.
- Use one direct command per line, such as
  `python -m pip install sample-shop==1.2.3`. Markdown uses plain or indented
  lines. In HTML, wrap commands in `<code>`. Nested spans are supported.
- Include at least one direct command for the chosen package in each file.
  Other packages, local wheel paths and commands with flags before the
  package fall outside the scan. The reader only understands this specific
  documentation convention.

## What should CI do with the result?

| Exit | Meaning |
| --- | --- |
| 0 | Every matched command passed unchanged in every file. |
| 1 | A command needs attention or a file lacks the required example. |
| 2 | The arguments, input files or changelog could not be used. |

Use `--json` for a report with file names, line numbers, issues and verified
suggestions. The application never executes instructions from the documents
or edits the files. Review the proposed command, update the source and rerun.

See [the Field Guide lesson](../../docs/43-release-check.md) for the SDK calls.
