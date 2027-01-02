# Which branch should I open?

Start on [main](https://github.com/rehanhsn/OriginMind-ORCH/tree/main) for the current code.
For the exact source behind a published package, choose a
[release tag](https://github.com/rehanhsn/OriginMind-ORCH/tags).
A branch below shows the work as it stood at the time. The lesson links
open the current explanation.

## Why did a passing test miss a shipping bug?

A calculator that rounds down gets 12 items right when each box holds six.
Try 13 items. Now you need three boxes. Follow the change from
[building the feature](25-features.md) through [finding the gap](26-challenge.md)
to [repairing the code](27-repair.md). If the test never ran, start with
[checking discovery](30-discovery.md) instead.

## How do we name a change?

Use `type/short-description` in lowercase. Name the behavior or problem.
For example, `fix/test-discovery` tells you where to look when a test goes
missing. Use `docs/` for explanations, `site/` for the website and
`benchmark/` for comparisons. Keep the problem, the change and the evidence
in the pull request so the branch name stays short.

## How does a draft get reviewed?

| Branch | What changed | Read |
| --- | --- | --- |
| [`feature/agent-roles`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/agent-roles) | Give the writer and reviewer different jobs using the same agent class. | [Lesson](01-agents.md) |
| [`feature/plan-validation`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/plan-validation) | Check dependencies and the shared call budget before any agent starts. | [Lesson](02-planning.md) |
| [`feature/openai-agents`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/openai-agents) | Let a writer and critic use OpenAI on request and track spending locally. | [Lesson](03-models.md) |
| [`feature/evidence-based-review`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/evidence-based-review) | Ask the critic to quote the words that need changing. | [Lesson](04-review.md) |
| [`benchmark/review-strategies`](https://github.com/rehanhsn/OriginMind-ORCH/tree/benchmark/review-strategies) | Run four review strategies on the same hints and record accuracy, time and cost. | [Lesson](05-benchmarks.md) |

## How do agents divide work and check the result?

| Branch | What changed | Read |
| --- | --- | --- |
| [`feature/specialist-delegation`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/specialist-delegation) | Let a parent assign work to specialists and combine their reports. | [Lesson](06-teams.md) |
| [`feature/parallel-agents`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/parallel-agents) | Run independent assignments together within a worker limit. | [Lesson](07-parallel.md) |
| [`feature/shared-workspace`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/shared-workspace) | Save project decisions and keep revisions of shared work. | [Lesson](08-memory.md) |
| [`feature/conflict-resolution`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/conflict-resolution) | Find an interface mismatch and send each correction to the right owner. | [Lesson](09-verification.md) |
| [`feature/integration-tests`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/integration-tests) | Run HTTP and SQLite tests, fix settings and rerun the suite even when the server returns 200. | [Lesson](10-execution.md) |
| [`feature/code-repair`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/code-repair) | Use a failed test to revise the Python function that reads an API response. | [Lesson](11-repair.md) |

## How does the team choose a plan and recover?

| Branch | What changed | Read |
| --- | --- | --- |
| [`feature/task-routing`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/task-routing) | Choose a review strategy using previous results, the budget and project checks. | [Lesson](12-routing.md) |
| [`feature/unseen-routing`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/unseen-routing) | Trace a decision and compare four review strategies on eight new goals. | [Lesson](33-unseen.md) |
| [`feature/preserve-wording`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/preserve-wording) | Keep valid one-key hints unchanged and test them against similar instructions that contain errors. | [Lesson](34-wording.md) |
| [`feature/semantic-verification`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/semantic-verification) | Keep equivalent actions while rejecting a different key, object or press count. | [Lesson](38-meaning.md) |
| [`feature/python-sdk`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/python-sdk) | Run a review team from a Python application and inspect the evidence for its decision. | [Python SDK](42-sdk.md) |
| [`feature/release-check`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/release-check) | Use the installed SDK in a separate application to catch outdated install commands before release. | [Release Check](43-release-check.md) |
| [`feature/live-providers`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/live-providers) | Connect OpenAI and Anthropic to the SDK and limit spending across reviews and retries. | [Live providers](44-providers.md) |
| [`feature/provider-comparison`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/provider-comparison) | Compare both providers on the same prompts and account for partial failures. | [Provider comparison](45-provider-comparison.md) |
| [`feature/reliable-routing`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/reliable-routing) | Measure confidence, retry challenged repairs and compare the results across projects. | [Lesson](41-reliability.md) |
| [`feature/brief-to-plan`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/brief-to-plan) | Turn a request into steps and check which ones depend on others. | [Lesson](13-plans.md) |
| [`feature/plan-recovery`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/plan-recovery) | Keep a finished introduction while the team recovers from an API failure. | [Lesson](14-recovery.md) |
| [`feature/recovery-history`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/recovery-history) | Record which recovery attempts passed verification for the same task. | [Lesson](15-lessons.md) |
| [`feature/knowledge-transfer`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/knowledge-transfer) | Try a recovery that worked on a related portfolio brief. | [Lesson](16-transfer.md) |
| [`benchmark/recovery-strategies`](https://github.com/rehanhsn/OriginMind-ORCH/tree/benchmark/recovery-strategies) | Compare no history, exact matches and related experience on the same outages. | [Lesson](17-learning.md) |
| [`feature/experience-confidence`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/experience-confidence) | Decide when past results justify trying a repair first or skipping a planner call. | [Lesson](18-confidence.md) |
| [`feature/environment-changes`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/environment-changes) | Separate recovery histories when a dependency changes. | [Lesson](19-environment.md) |
| [`feature/runtime-monitoring`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/runtime-monitoring) | Watch what happens during a retry and change course if the result contradicts earlier evidence. | [Lesson](20-runtime.md) |

## How do agents change real code?

| Branch | What changed | Read |
| --- | --- | --- |
| [`feature/project-testing`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/project-testing) | Inspect a Python checkout and test proposed edits in a temporary copy. | [Lesson](21-projects.md) |
| [`feature/bug-repair`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/bug-repair) | Find why an order of exactly $50 still incurs a shipping fee. | [Lesson](22-bugs.md) |
| [`feature/multi-file-repair`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/multi-file-repair) | Resolve conflicting edits and check that the cart and receipt agree on the $50 order. | [Lesson](23-coordination.md) |
| [`feature/python-definitions`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/python-definitions) | Generate missing functions, classes and imports from failing tests. | [Lesson](24-definitions.md) |
| [`feature/multi-file-features`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/multi-file-features) | Connect box counting and shipping charges across modules. | [Lesson](25-features.md) |
| [`feature/edge-case-tests`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/edge-case-tests) | Test a partial box and see whether the suite catches a calculator that always rounds down. | [Lesson](26-challenge.md) |
| [`feature/test-driven-repair`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/test-driven-repair) | Retry the implementation while keeping the independent tests fixed. | [Lesson](27-repair.md) |

## How do we ship and measure the package?

| Branch | What changed | Read |
| --- | --- | --- |
| [`build/python-package`](https://github.com/rehanhsn/OriginMind-ORCH/tree/build/python-package) | Install the CLI and run offline examples outside the checkout. | [Lesson](28-package.md) |
| [`release/verified-archives`](https://github.com/rehanhsn/OriginMind-ORCH/tree/release/verified-archives) | Check release archives and verify the files downloaded from the package indexes. | [Lesson](29-release.md) |
| [`fix/test-discovery`](https://github.com/rehanhsn/OriginMind-ORCH/tree/fix/test-discovery) | Report missing tests even when the discovered tests all pass. | [Lesson](30-discovery.md) |
| [`benchmark/independent-review`](https://github.com/rehanhsn/OriginMind-ORCH/tree/benchmark/independent-review) | Measure what a critic adds to basic and exact checks on 24 hints. | [Lesson](31-review.md) |
| [`benchmark/branch-capacity`](https://github.com/rehanhsn/OriginMind-ORCH/tree/benchmark/branch-capacity) | Compare three ways to share agent slots and calls across 28 inputs. | [Lesson](32-capacity.md) |
| [`benchmark/project-routing`](https://github.com/rehanhsn/OriginMind-ORCH/tree/benchmark/project-routing) | Try repairs separately and together, then grade the selected code with an extra test. | [Lesson](35-project-routing.md) |
| [`feature/run-metrics`](https://github.com/rehanhsn/OriginMind-ORCH/tree/feature/run-metrics) | Time a command and count shared model requests, tokens and estimated cost once. | [Lesson](36-run-metrics.md) |
| [`benchmark/live-routing`](https://github.com/rehanhsn/OriginMind-ORCH/tree/benchmark/live-routing) | Compare local and model choices against four strategies on one shared hint. | [Lesson](37-live-routing.md) |

## Where are the project and website changes?

| Branch | What changed | Read |
| --- | --- | --- |
| [`refactor/project-layout`](https://github.com/rehanhsn/OriginMind-ORCH/tree/refactor/project-layout) | Separate application code, examples, tests and lessons. | [Architecture](notes.md) |
| [`docs/field-guide`](https://github.com/rehanhsn/OriginMind-ORCH/tree/docs/field-guide) | Group the lessons by question and name workflows by what they do. | [Field Guide](README.md) |
| [`docs/branch-guide`](https://github.com/rehanhsn/OriginMind-ORCH/tree/docs/branch-guide) | Connect the branch names to the code changes and explain which commands to run. | [Commands](commands.md) |
| [`release/v0.3.0`](https://github.com/rehanhsn/OriginMind-ORCH/tree/release/v0.3.0) | Prepare the v0.3.0 package version and publishing defaults. | [Release](29-release.md) |
| [`release/v0.4.0`](https://github.com/rehanhsn/OriginMind-ORCH/tree/release/v0.4.0) | Check the routing package and show how to try it before publication. | [Package](28-package.md) |
| [`docs/v0.4.0-release`](https://github.com/rehanhsn/OriginMind-ORCH/tree/docs/v0.4.0-release) | Connect the package page and review lab to the published wheel. | [Release](29-release.md) |
| [`release/sdk`](https://github.com/rehanhsn/OriginMind-ORCH/tree/release/sdk) | Check the SDK result fields against an installed client and prepare both v0.6.0 distributions. | [SDK](42-sdk.md) |
| [`docs/v0.6.0-release`](https://github.com/rehanhsn/OriginMind-ORCH/tree/docs/v0.6.0-release) | Connect the website and Field Guide to the published Python SDK and its offline examples. | [SDK](42-sdk.md) |
| [`docs/v0.5.0-release`](https://github.com/rehanhsn/OriginMind-ORCH/tree/docs/v0.5.0-release) | Update the review lab and install instructions for the public v0.5.0 wheel. | [Reliability](41-reliability.md) |
| [`docs/quick-start`](https://github.com/rehanhsn/OriginMind-ORCH/tree/docs/quick-start) | Connect the globe to the examples and restore the missing review chart. | [Website](../WEBSITE.md) |
| [`site/package-page`](https://github.com/rehanhsn/OriginMind-ORCH/tree/site/package-page) | Move the installation guide and examples to `/package` and keep old `/start` links working. | [Website](../WEBSITE.md) |

## Which branches preserve earlier website work?

| Branch | What changed | Commit |
| --- | --- | --- |
| [`archive/website-drafts`](https://github.com/rehanhsn/OriginMind-ORCH/tree/archive/website-drafts) | Remove the early atlas and brief folders. Two cleanup commits remain outside main. | [5d3b21a](https://github.com/rehanhsn/OriginMind-ORCH/commit/5d3b21a) |
| [`archive/upload-cleanup`](https://github.com/rehanhsn/OriginMind-ORCH/tree/archive/upload-cleanup) | Remove a nested copy of the uploaded website files. | [418a8cd](https://github.com/rehanhsn/OriginMind-ORCH/commit/418a8cd) |
| [`archive/upload-cleanup-copy`](https://github.com/rehanhsn/OriginMind-ORCH/tree/archive/upload-cleanup-copy) | Keep the second name for the same cleanup commit. It contains no extra edits. | [418a8cd](https://github.com/rehanhsn/OriginMind-ORCH/commit/418a8cd) |

## Why do some old pull requests have different names?

The original discussions record the names used at the time. The early
pull requests followed one another from branch to branch. Their code
reached `main` together in [the project reorganization](https://github.com/rehanhsn/OriginMind-ORCH/commit/775bb59).
A closed discussion can still describe code that shipped.

[Back to the Field Guide](README.md)
