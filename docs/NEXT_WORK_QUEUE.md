<!-- SPDX-License-Identifier: MPL-2.0 -->
# AnoSecureKit Community Next Work Queue

Status: CURRENT

The maintenance queue covers Linux and Windows only.

This page tracks current maintenance. [REVIVAL_PLAN.md](REVIVAL_PLAN.md)
is the historical record of the earlier maintenance phases.
The 2026-11-15 maintenance instruction supersedes the historical frozen queue.

- Phases 1–2: merged in PRs #1–#2; output security and deterministic I/O faults.
- Phase 3: **bounded verification complete**, including the opt-in valid SKP1
  campaign. See the [fuzz and coverage evidence](COVERAGE.md#phase-3-bounded-verification).
- Phase 4: merged in PRs #3–#4; additive verification APIs and shared ABI gates.
- Phase 5: merged in PR #5; CLI password file/descriptor/prompt handling.
- Phase 6: release engineering assessment in [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md).
- [v0.4.1](RELEASE_AND_EVIDENCE_STATUS.md#current-maintenance-evidence) is the
  current stable release. Follow the [support policy](../SECURITY.md#supported-versions)
  and track outstanding [CodeQL review](https://github.com/anothel/AnoSecureKit-Community/issues/10).

## 1.0.0 stabilization

Development targets 1.0.0. Before publication, review outstanding alerts,
exercise the installed CLI on native Windows, verify package transfer and
cleanup, test 0.4.1 consumers against 1.0.0 and check the release notes
against the candidate. Follow the [release checklist](RELEASE_CHECKLIST.md).

OpenSSL remains the only shipped production provider. Preserve public identities
and v1 formats. The next version, release authorization and any alert
disposition require separate decisions. Keep the approved release text
in [docs/RELEASE_NOTES.md](RELEASE_NOTES.md).
