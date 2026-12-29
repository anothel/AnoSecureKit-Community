<!-- SPDX-License-Identifier: MPL-2.0 -->

# Security Policy

## Reporting A Vulnerability

Do not report security vulnerabilities through public GitHub issues.

Sign in to GitHub and open a private report through GitHub Security Advisories:
<https://github.com/anothel/AnoSecureKit-Community/security/advisories/new>.

If reporting is unavailable, retry later. Do not publish details
until a fixed release or advisory is ready.

Include enough information to reproduce and classify the issue:

- AnoSecureKit version, tag, or commit
- OS, compiler, CMake, and OpenSSL versions
- OpenSSL provider configuration if relevant
- minimal reproducer
- expected behavior
- actual behavior
- affected API, CLI command, or serialized format
- whether plaintext, keys, passwords, or authenticated data may be exposed
- exploitability assumptions

## Supported Versions

Only the latest stable Community release receives maintenance for the standalone
CLI and public SDK on Linux and Windows. Maintenance ends when the next stable
release supersedes it. There is no guaranteed response time.

The latest stable release is v0.4.0. The next version, 0.4.1, is unpublished.
See docs/REVIVAL_PHASE6_RESULTS.md for historical evidence gaps.
No external security audit has occurred.

Published v0.4.0 generic CLI output can create key or plaintext files with mode
`0644` under a POSIX `umask 022`. Unpublished main retains the maintenance fix using exclusive temporary-file
creation and mode `0600`. That fix is not in the published v0.4.0 Release;
check existing file permissions separately.

## Disclosure

We coordinate disclosure before publishing details. A report does not
guarantee a fix, advisory or release.

## Scope

In scope:

- authentication bypass
- plaintext exposure caused by AnoSecureKit
- key, nonce, or AAD misuse caused by AnoSecureKit
- unsafe output-file behavior
- parser crashes or memory safety issues caused by malformed AnoSecureKit packets
  or files
- misleading security documentation that could cause unsafe use

Out of scope:

- vulnerabilities in caller code
- insecure storage or transmission of caller-provided keys or passwords
- compromised operating systems, filesystems, shells, or build hosts
- unsupported OpenSSL versions
- misuse of APIs after documented preconditions are ignored

## Security Claims

AnoSecureKit Community uses OpenSSL 3.x as its only shipped production provider.
Its external provider seam is build-tree-only. Community does not include
Enterprise proprietary code or an AnoCrypto-C adapter and makes no KCMVP, FIPS,
certification, validation, security-audit, or public-sector approval claim.

## Security Release Notes

Security-impacting releases should
mention the affected surface, fixed version, upgrade instructions, and whether
existing `SKT1`, `SKF1`, or `SKP1` data needs to be regenerated.
