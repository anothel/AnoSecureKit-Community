<!-- SPDX-License-Identifier: MPL-2.0 -->
# AnoSecureKit Community Current Status

Community supports Linux and Windows only. See the [support matrix](../README.md#supported-platforms).

[Community v1.0.0](https://github.com/anothel/AnoSecureKit-Community/releases/tag/v1.0.0)
is the latest stable release at `592d9bc1cd8b1706e8eedfb500be12c7d26a68d6`.
Only the latest stable CLI and public SDK receive maintenance. See the
[security policy](../SECURITY.md#supported-versions), the
[reviewed revision and CI results](RELEASE_AND_EVIDENCE_STATUS.md#current-maintenance-evidence)
and the [release checklist](RELEASE_CHECKLIST.md).

A CMake request for 0.4.1 cannot select 1.0.0. Install the SDK in a new
prefix and rebuild consumers using the [migration guide](RELEASE_NOTES.md#upgrading-from-v041).
Existing SKT1, SKF1 and SKP1 data need no conversion.

Changes since v0.4.0 include private CLI output creation on POSIX, handling
for late I/O errors, public C++ file verification APIs, shared-library export
checks and additional CLI password input options.
See the [file recovery guide](FILE_RECOVERY_GUIDE.md)
for credential handling and the [CLI reference](CLI.md#choosing-a-restore-destination)
for Linux verified stdout and output limits.

Phase 3 **bounded verification is complete**. Six 60-second fuzz campaigns
recorded 480,379 executions. Full-suite coverage measured 1842/1983 lines and
1748/2605 branches. See the [Phase 3 evidence](COVERAGE.md#phase-3-bounded-verification)
for exact revisions, runs and limits. Phase 6 assessed release readiness separately
in [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md). Historical results apply
only to their named revisions. See the
[Windows installation checks and limits](RELEASE_AND_EVIDENCE_STATUS.md#current-maintenance-evidence).
Applications must check all pipeline stages and discard provisional output
on failure or cancellation.

OpenSSL 3.x is the only shipped Community production provider. External providers
are build-tree-only without fallback. Include root/namespace/CLI/package remain
anosecurekit; target remains anosecurekit::anosecurekit. SKT1/SKF1/SKP1 v1 bytes,
scrypt parameters and the `anosecurekit file sealing v1` label are preserved.

Some v0.4.0 CLI commands could create files with mode `0644` under a POSIX
`umask 022`. Upgrade to v1.0.0 and review existing permissions. On Windows,
use a directory with a restrictive ACL. Late errors can leave a committed
file in place. Bytes written to a stream or stdout cannot be recalled.

Track unresolved CodeQL review in [issue #10](https://github.com/anothel/AnoSecureKit-Community/issues/10).
A successful analysis run does not close outstanding alerts.
No external security audit, certification, FIPS/KCMVP status, secure-erasure
promise, support SLA or Enterprise alignment claim is made.
