# Roadmap

## First Python release

[From checkout to package](28-package.md) covers local builds and fresh
installations of the wheel and source archive.

[First public release](29-release.md) follows a checked build from a
version tag to GitHub, TestPyPI and PyPI. Each index upload has a separate
installation check. See the [release history](https://github.com/rehanhsn/OriginMind-ORCH/releases)
for available downloads.

## Project reliability in 0.2.0

[The test that never ran](30-discovery.md) covers offline diagnostics,
test discovery gaps and machine-readable reasons for stopped runs.

## Review and capacity in [v0.3.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.3.0)

### Independent review

[When does a critic help?](31-review.md) compares verification with and
without review on 24 fresh hints and tracks extra work alongside accuracy.

### Branch capacity

[Where did the spare slots go?](32-capacity.md) measures unused agent slots
and calls across 28 matched inputs. It separates doing less work from
running the same assignments faster.

## Routing in [v0.4.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.4.0)

[Try the review lab](review-lab.md) or [check a local build](28-package.md#build-and-check-the-files).
The [release checklist](29-release.md#maintainer-checklist) explains how we verified the files on both package indexes.

[Who should check a hint the team has never seen?](33-unseen.md)
traces the selected route and compares it with four fixed strategies on
eight new goals. The experiment separates familiar formats from 24 new
patterns and counts what happens when the budget runs out.

[When should a writer leave a hint alone?](34-wording.md) compares
nine pairs of hints. The router can keep a complete one-key instruction
while rejecting an extra press. Recognizing synonyms remains open.

[Which repair should run first?](35-project-routing.md) compares
three fixed repair strategies with a router on six small projects.
A separate replay checks a two-file repair from OriginMind's history.

[What did this run cost?](36-run-metrics.md) measures elapsed time and
counts model requests, confirmed tokens and estimated API costs by role.

[When is a model worth asking for a second opinion?](37-live-routing.md)
compares a local router and an optional model decision on a single draft.
Check both valid wording and near misses before drawing conclusions about
the value of model routing.

## Reliable routing in [v0.5.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.5.0)

[Did the instruction change?](38-meaning.md) tests when an agent can
keep a different expression of the same action. The vocabulary covers
five groups of single-key instructions. Unfamiliar phrases still need
review. [Confidence](39-confidence.md) measures when to ask for help.
[Recovery](40-recovery.md) tries alternative edits before final grading.
The [reliability report](41-reliability.md) compares both the decisions
and their cost. Next, test on independently submitted fixes and measure
whether the confidence estimates transfer to unfamiliar projects.

## How can another project use OriginMind? · [v0.6.0](https://github.com/rehanhsn/OriginMind-ORCH/releases/tag/v0.6.0)

The [Python SDK](42-sdk.md) brings planning, review, routing and project
checks into one interface. A shop can supply its own rule for free shipping
and keep rejected quotes out of its checkout. [Release Check](43-release-check.md)
now runs against both installed formats in CI. It uses the first attempt
to explain a stale command and the verified answer to suggest a fix.
The [result contract](42-sdk.md#which-fields-can-my-application-rely-on)
keeps the original six fields. The installed client checks typed review
attempts and refuses to approve files without matching evidence.

[Live providers](44-providers.md) share the existing spending ledger.
One OpenAI draft passed a local shipping check. The Anthropic adapter
has offline contract coverage. The [provider comparison](45-provider-comparison.md)
can now measure both on three matched prompts. A live comparison with
both providers remains unmeasured.

## Direction

- A coordinator that chooses strategy, model and roles for each goal.
- Workers that request specialists within limits.
- Critics that challenge an approach before expensive work and review results with concrete evidence and fixes.
- Independent checks that can veto approval.
- Saved history, capped retries, stall detection and honest reporting of uncertainty.

The long-term aim is results verified for the user within time, cost and permission limits.

## Any model

Run with any model through one interface, test each the same way and publish accuracy, speed and cost, including a comparison on new tasks. Equal performance cannot be promised.
