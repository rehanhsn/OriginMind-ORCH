# First public release

An installed package worked on the author's machine. How can someone else
tell that the files they download are the ones that passed the tests?

| Step | What the team checks |
| --- | --- |
| Pull request | The suite passes on Python 3.10 through 3.15. Both package formats install in separate environments. |
| Version tag | The tag matches the package version in `app/__init__.py`. The same checks run again. |
| GitHub release | The checked wheel, source archive and list of SHA-256 hashes travel together. |
| TestPyPI | The rehearsal uses the GitHub files. A clean environment installs the wheel from the test index. |
| PyPI | The public upload uses the same files after the rehearsal succeeds. A new environment checks the public install. |

## Follow the files

A wheel installs the toolkit. The source archive lets someone build it
again. Rebuilding can change file hashes, even with the same source.
For this reason the publishing workflow downloads the GitHub release
files and carries those exact bytes forward.

The [archive check](../tools/check_release.py) compares package metadata,
paths, Python sources and bundled JSON against the checkout. Unknown files
stop the release. The [index check](../tools/check_index.py) compares both
public file hashes with the released copies, then requires the expected
wheel hash during installation. It runs all eight offline examples in a
fresh working directory.

## Install from GitHub

Use the previous release for this example while v0.4.0 awaits publication.
For the new version, [install a local build](28-package.md#install-a-local-build).

On the [v0.3.0 release page](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.3.0),
choose the wheel under **Assets**. In the download directory, with your
Python environment activated, run

    python -m pip install --no-index ./originmind-0.3.0-py3-none-any.whl
    originmind --version
    originmind example repair

The generated GitHub source code ZIP is a snapshot of the repository.
Use the attached `originmind-0.3.0.tar.gz` for the Python source distribution.

To install the same version directly from [PyPI](https://pypi.org/project/originmind/0.3.0/), run

    python -m pip install --upgrade originmind==0.3.0

The examples run offline. Installing the toolkit does not give anyone
access to another user's API key or usage history.

## Maintainer checklist

1. Review the [package checks](../.github/workflows/checks.yml) before
   merging. Confirm the package version, read the release changes and
   verify that the tag is unused. For a local rehearsal, build the files
   as in [From checkout to package](28-package.md) and run
   `python tools/check_release.py --dist dist/v0.4.0 --tag v0.4.0`.
2. Stop here until publication is approved. Pushing a `v*` tag on the tested
   merge on `main` starts a public GitHub release.
   The [GitHub release workflow](../.github/workflows/release.yml) checks
   the tagged commit before attaching files. Verify the release assets
   and compare both hashes against `SHA256SUMS`.
3. For the first upload, configure a pending GitHub publisher on
   [TestPyPI](https://test.pypi.org/manage/account/publishing/) and
   [PyPI](https://pypi.org/manage/account/publishing/). The accounts and
   environments are separate. Use the values below.
4. From the [Publish package workflow](https://github.com/rehanhsn/OriginMind-ORCH/actions/workflows/publish.yml),
   choose **Run workflow** on `main`. Use the released tag and
   `testpypi`. Wait for the installation check to pass.
5. Run the same workflow with `pypi` for the approved public release.
   Confirm both the project page and the verification job. If an upload
   succeeded but verification failed, retry the verification job only.

| Publisher field | TestPyPI | PyPI |
| --- | --- | --- |
| Project | `originmind` | `originmind` |
| Owner | `rehanhsn` | `rehanhsn` |
| Repository | `OriginMind-ORCH` | `OriginMind-ORCH` |
| Workflow filename | `publish.yml` | `publish.yml` |
| Environment | `testpypi` | `pypi` |

Only the upload job requests a short-lived publishing identity. No package
index password belongs in the repository or in a workflow input. See
[PyPI's guide to first-time publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
for how the project is created on the first successful upload.

---

[Previous ← From checkout to package](28-package.md) | [Field Guide](README.md) | [Next → The test that never ran](30-discovery.md)
