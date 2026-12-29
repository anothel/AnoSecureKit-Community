<!-- SPDX-License-Identifier: MPL-2.0 -->
# AnoSecureKit Community Current Status

Community supports Linux and Windows only. See the [support matrix](../README.md#supported-platforms).

Published release remains v0.4.0 at `694459ebe497d15ba75ef76a52fa7c36ddd7bcce`.
The next release is 0.4.1. It remains unpublished pending separate approval.
Only the latest stable CLI and public SDK receive maintenance. See the
[security policy](../SECURITY.md#supported-versions), the
[reviewed revision and CI results](RELEASE_AND_EVIDENCE_STATUS.md#current-maintenance-evidence)
and the [release checklist](RELEASE_CHECKLIST.md).

Merged maintenance includes private CLI output regressions, deterministic Linux
I/O fault tests and cleanup/error fixes, additive C++ file verification APIs,
shared export allowlists and installed/relocated consumers, and CLI password
file/descriptor/prompt sources. The selected API/ABI work from develop/v0.5.0 is
absent from published v0.4.0. See the [file recovery guide](FILE_RECOVERY_GUIDE.md)
for credential handling and the [CLI reference](CLI.md#choosing-a-restore-destination)
for Linux verified stdout and output limits.

Phase 3 **bounded verification is complete**. Six 60-second fuzz campaigns
recorded 480,379 executions. Full-suite coverage measured 1842/1983 lines and
1748/2605 branches. See the [Phase 3 evidence](COVERAGE.md#phase-3-bounded-verification)
for exact revisions, runs and limits. Phase 6 assessed release readiness separately
in [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md). Historical results apply
only to their named revisions. [Windows installed-package acceptance](https://github.com/anothel/AnoSecureKit-Community/issues/8)
and independent security review remain open. Applications must check all
pipeline stages and discard provisional output on failure or cancellation.

OpenSSL 3.x is the only shipped Community production provider. External providers
are build-tree-only without fallback. Include root/namespace/CLI/package remain
anosecurekit; target remains anosecurekit::anosecurekit. SKT1/SKF1/SKP1 v1 bytes,
scrypt parameters and the `anosecurekit file sealing v1` label are preserved.

Published v0.4.0 generic CLI outputs may be 0644 under umask 022. The unpublished
main fix uses exclusive private temporary files (0600 maximum grant on POSIX).
Post-commit filesystem errors can leave output present; stream/stdout output
cannot be rolled back. Parent-directory and filesystem assumptions still apply.

Track unresolved CodeQL review in [issue #10](https://github.com/anothel/AnoSecureKit-Community/issues/10).
A successful analysis run does not close outstanding alerts.
No external security audit, certification, FIPS/KCMVP status, secure-erasure
promise, support SLA or Enterprise alignment claim is made.
