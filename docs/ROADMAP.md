<!-- SPDX-License-Identifier: MPL-2.0 -->
# AnoSecureKit Community Roadmap

Status: COMPATIBILITY ENTRY POINT

The canonical queue is [docs/NEXT_WORK_QUEUE.md](NEXT_WORK_QUEUE.md). This page
must not carry a second task list. [REVIVAL_PLAN.md](REVIVAL_PLAN.md)
records the historical maintenance phases.

## Current Direction

Maintenance covers Linux and Windows only.

PRs #1–#5 are merged. Phase 6 records release engineering and remaining risks.
Phase 3 bounded verification is complete. See the
[fuzz and coverage evidence](COVERAGE.md#phase-3-bounded-verification).
[Community v0.4.1](RELEASE_AND_EVIDENCE_STATUS.md#current-maintenance-evidence)
is the latest stable release.
Selecting the next release version requires an explicit maintainer decision.
The current development target is 1.0.0. Publication requires separate approval.
Keep OpenSSL 3.x as the only shipped Community production provider, the external
seam build-tree-only without fallback, and preserve public identities and v1 formats.

## Release Verification Entry Point

```sh
cmake --build build --config Release --target release-preflight
```

See [current release evidence](RELEASE_AND_EVIDENCE_STATUS.md) and the
[historical Phase 6 assessment](REVIVAL_PHASE6_RESULTS.md).

## Intake Rules

New work needs a scope, a runnable check, and a rollback path. Maintenance does
not authorize publication, tag changes, alert dismissal, or a support SLA.
