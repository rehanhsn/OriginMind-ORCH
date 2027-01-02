# Changelog

## [0.6.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.6.0)

- Read `result.verified_answer` to withhold unchecked drafts. Inspect typed `Attempt` records through `result.attempts`. The six serialized result fields stay the same.
- Require evidence for the original install command in Release Check. A correction can never turn a stale file green.

- [Compare providers](docs/45-provider-comparison.md) on matched tasks. Test the grader offline or opt in to paid calls with one shared budget.
- Choose [OpenAI or Anthropic](docs/44-providers.md) for SDK drafts, plan previews and review roles. Share a request and cost limit across attempts, inspect errors and opt in to bounded retries.
- Use the [Python SDK](docs/42-sdk.md) to plan and run workflows, plug in a review team, check hints and inspect proposed project changes.
- Read structured results, verification evidence and timing directly in Python. The existing command line remains available.
- Check install commands in the guides and website with [Release Check](docs/43-release-check.md), a separate SDK client tested against both package formats.

## [0.5.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.5.0)

- Keep [equivalent instructions](docs/38-meaning.md) and compare them with the original templates.
- Estimate whether a hint can be kept and request stronger verification with [adaptive review](docs/39-confidence.md).
- Challenge passing code with a separate regression test and [retry proposed edits](docs/40-recovery.md) before final grading.
- Compare the routing policies on [64 hints, six projects and 50 seeded faults](docs/41-reliability.md). Use `reliability --check` to fail a regression run on unresolved cases.

## [0.4.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.4.0)

### Which tasks need another review?

- Trace the router's choice with `run --trace`. Compare four strategies on [32 drafts across eight new goals](docs/33-unseen.md) with `unseen`.
- Try [nine pairs of hints](docs/34-wording.md) with `unseen --pairs`. The router kept eight of nine valid drafts unchanged. It still rewrites some synonyms.
- Explore the pairs in the [review lab](lab.html). Presets replay Python decisions. Custom text stays in the browser.
- Compare three repair strategies and the router on [six Python projects](docs/35-project-routing.md) with `project-routing`. Separate grading tests expose missed edge cases.

### What does another review cost?

- Put [`--metrics` or `--metrics-json`](docs/36-run-metrics.md) before a command to see elapsed time, token counts, estimated costs and unresolved reservations.
- Use [`live-routing`](docs/37-live-routing.md) offline to compare decisions on a shared hint. Adding `--live` asks OpenAI to choose a route and run reviews. It can incur charges.

### Fixes

- Packing and shipping now use integer arithmetic to count partial boxes exactly, including orders above `2**53` items.
- The lab counts characters the same way Python does, including characters such as emoji.

## [0.3.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.3.0)

- Compare the effect of a critic on [24 hints](docs/31-review.md).
- Compare [team allocations](docs/32-capacity.md) under a shared budget.

## 0.2.0

- Added offline diagnostics and [test discovery checks](docs/30-discovery.md).

[Earlier releases](https://github.com/rehanhsn/OriginMind-ORCH/releases)
