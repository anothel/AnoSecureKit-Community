<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit Community

**Protect files and messages with a C++20 library and a command-line tool.**

[![Build and package](https://github.com/anothel/AnoSecureKit-Community/actions/workflows/anosecurekit-ci.yml/badge.svg?branch=main)](https://github.com/anothel/AnoSecureKit-Community/actions/workflows/anosecurekit-ci.yml)
[![License](https://img.shields.io/badge/license-MPL--2.0-blue)](LICENSE)

[Quick start](#quick-start) · [C++ SDK](#c-sdk) · [CLI guide](docs/CLI.md) · [Documentation](docs/DOCUMENT_INDEX.md) · [Releases](https://github.com/anothel/AnoSecureKit-Community/releases) · [Website](https://anothel.github.io/anosecurekit-community/)

Encrypt a file with a password or a raw key, verify it without writing plaintext,
then restore it to a new path. For smaller messages, the packet API authenticates
the entire message before returning plaintext.

> [!IMPORTANT]
> **[Upgrade to v0.4.1](https://github.com/anothel/AnoSecureKit-Community/releases/tag/v0.4.1)**
> before writing sensitive files on shared systems. With a POSIX `umask 022`,
> some v0.4.0 CLI commands could create keys or plaintext files with mode
> `0644`. The v0.4.1 CLI requests `0600` or stricter for files it creates
> on POSIX. The shell controls redirected output.
> [Review existing permissions](docs/RELEASE_NOTES.md#security-and-upgrade-guidance)
> separately. The upgrade leaves existing files unchanged.

This checkout targets **1.0.0**. The latest stable release is **v0.4.1**.
See [upgrading from v0.4.1](docs/RELEASE_NOTES.md#upgrading-from-v041)
before changing a CMake version constraint.

## Quick start

### Build from the current checkout

Use CMake 3.20+, a C++20 compiler and OpenSSL 3.x development files.
On Debian or Ubuntu, install `build-essential cmake libssl-dev`.
Run these commands from the repository root in a fresh build directory.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DANOSECUREKIT_BUILD_TESTS=OFF
cmake --build build --config Release
cmake --install build --config Release --prefix "$PWD/stage"
./stage/bin/anosecurekit --version
```

On Windows, start PowerShell in the repository root. Set `VCPKG_ROOT` to your
actual vcpkg installation directory (the one containing `vcpkg.exe`). Use a
fresh build directory and install OpenSSL for the same x64 triplet.

```powershell
& "$env:VCPKG_ROOT/vcpkg.exe" install openssl:x64-windows
cmake -S . -B build -DANOSECUREKIT_BUILD_TESTS=OFF -DVCPKG_TARGET_TRIPLET=x64-windows -DCMAKE_TOOLCHAIN_FILE="$env:VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake"
cmake --build build --config Release
cmake --install build --config Release --prefix "$PWD/stage"
$env:PATH = "$env:VCPKG_ROOT/installed/x64-windows/bin;$env:PATH"
.\stage\bin\anosecurekit.exe --version
```

### Inspect the file version

Builds from this checkout keep the three-part product version for the SDK,
`--version`, packages and release tags. The executable and shared library
also record a fourth part for the build number. To set it, add
`-DANOSECUREKIT_BUILD_NUMBER=4527` to the CMake configure command. Use a
decimal integer from 0 to 65535 without leading zeros. The default is 0
locally or `GITHUB_RUN_NUMBER` on GitHub Actions. For example,
`1.0.0.4527` identifies build 4527 of product `1.0.0`. Reruns share that number.
Use the workflow, run ID, attempt and checksums to identify an exact artifact.

On Windows, inspect **Properties → Details → File version** for the EXE or
DLL. On Linux, use `readelf -p .anosecurekit.version stage/bin/anosecurekit`
or inspect the shared library the same way. This metadata was added after
the v0.4.1 release. Static libraries have no standalone file version.

### Protect and restore a file

Use a test file named `plain.bin`, two unused output paths and a
[supported terminal](docs/CLI.md#password-input-sources). For this first
run, choose a disposable ASCII password. Wait for each prompt before typing
the same password and continue only if the command succeeds.

```sh
./stage/bin/anosecurekit seal-file-password --in plain.bin --out sealed.skp --password-prompt --confirm-password
./stage/bin/anosecurekit verify-file-password --in sealed.skp --password-prompt
./stage/bin/anosecurekit open-file-password --in sealed.skp --out restored.bin --password-prompt
```

Verification exits with code 0 on success and writes no plaintext. Compare
`restored.bin` with `plain.bin` using `cmp plain.bin restored.bin` on Linux or
`fc.exe /b plain.bin restored.bin` on Windows.

Confirmation is available only when sealing with an interactive prompt.
Password bytes depend on the terminal encoding. For portable non-ASCII input,
use a protected password file with consistent bytes. See [docs/CLI.md](docs/CLI.md)
for password sources, raw keys, pipes and exit codes.

## C++ SDK

Save this example as `main.cpp` in a separate application directory.
The key exists only for this round trip. An application that needs to decrypt
later must manage its own keys.

```cpp
#include <anosecurekit/anosecurekit.hpp>
#include <cstddef>

int main()
{
    const anosecurekit::bytes message{std::byte{0x41}, std::byte{0x42}};
    const auto key = anosecurekit::generate_key();
    const auto packet = anosecurekit::encrypt(message, key);
    const auto restored = anosecurekit::decrypt(packet, key);
    return restored == message ? 0 : 1;
}
```

Place this `CMakeLists.txt` beside it. Configure with `CMAKE_PREFIX_PATH` set
to the absolute path of the `stage` directory above. Use the same toolchain
and Release configuration as the installed SDK.

```cmake
cmake_minimum_required(VERSION 3.20)
project(example LANGUAGES CXX)
find_package(anosecurekit CONFIG REQUIRED)

add_executable(example main.cpp)
target_compile_features(example PRIVATE cxx_std_20)
target_link_libraries(example PRIVATE anosecurekit::anosecurekit)
```

The API reports failures with `anosecurekit::error`. Handle errors before
using output. See [examples/basic](examples/basic) for a tested consumer.

## Public API

| Goal | Functions and types |
| --- | --- |
| Protect a message (`SKT1`) | `encrypt`, `decrypt`, `packet_encryptor`, `packet_decryptor` |
| Protect a file with a key (`SKF1`) | `seal_file`, `open_file`, `verify_file` |
| Protect a file with a password (`SKP1`) | `seal_file_with_password`, `open_file_with_password`, `verify_file_with_password` |
| Manage key material | `generate_key`, `wrap_key`, `unwrap_key`, `random_bytes`, `random_token` |
| Hash, derive and compare | `sha256`, `hmac_sha256`, `hkdf_sha256`, `constant_time_equal` |
| Encode and decode | `hex_encode` / `hex_decode`, `base64_encode` / `base64_decode`, `base64url_encode` / `base64url_decode` |
| Inspect the build | `version`, `version_major`, `version_minor`, `version_patch` |

Both [file verification functions](docs/PUBLIC_FILE_VERIFICATION_API.md) accept
a path or an input stream in the development source. They authenticate the
complete file without producing plaintext output. See the [public headers](include/anosecurekit)
for signatures and [format reference](docs/FORMAT.md) for compatibility.

<details>
<summary>Feature and algorithm details</summary>

- Hex encode and decode.
- Base64 encode and decode.
- Base64URL encode and decode.
- SHA-256 digest.
- HMAC-SHA-256 digest.
- HKDF-SHA-256 key derivation.
- Constant-time byte comparison for equal-length secret values.
- Cryptographically secure random bytes.
- URL-safe random token generation.
- AES-256-GCM packet encryption and decryption.
- Move-only packet streaming encryptor and decryptor for `SKT1`.
- AES-256-GCM key wrapping helpers.
- Chunked file sealing and opening with path and stream APIs.
- Password-based chunked file sealing and opening with `SKP1` and scrypt.

</details>

## Supported platforms

Community supports Linux and Windows only. Historical release records retain
their original platform inventories.

| Platform | Compiler | OpenSSL 3.x |
| --- | --- | --- |
| Linux | GCC or Clang | System packages |
| Windows | MSVC | vcpkg |

OpenSSL Crypto 3.x is the only shipped production provider. External provider
hooks are build-tree only. See the [backend contract](docs/BACKEND_AND_PROVIDER_CONTRACT.md)
and [repository boundaries](docs/CROSS_REPOSITORY_BOUNDARY.md).

## Security boundaries

- Prefer path APIs for file restoration. They refuse existing outputs and use
  exclusive temporary files (POSIX `0600` or stricter). A post-commit sync
  error can leave the final file present. Check the destination before retrying.
- File streams and default CLI `--out -` may deliver authenticated chunks before
  a later failure. Stage output privately and discard it on failure or cancellation.
  Linux `--verified-stdout` requires `O_TMPFILE` support and enough temporary space.
  Windows rejects it. A failed stdout write can still leave partial output.
- Packet streaming plaintext remains unauthenticated until `finalize()` succeeds.
- Applications own key storage, logging and provider configuration. Memory
  erasure is not guaranteed. The library has had no external security audit
  and makes no FIPS, KCMVP or certification claims.

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the one-command local release check.
Use a separate test build with Python 3.7+ for POSIX CLI security tests.

<details>
<summary>Developer checks and packaging</summary>

Run from a clean checkout with tests enabled.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DANOSECUREKIT_BUILD_TESTS=ON
cmake --build build --config Release --target check
cmake --build build --config Release --target examples-check
cmake --build build --config Release --target package-check
cmake --build build --config Release --target release-workflow-check
cmake --build build --config Release --target release-notes-check
cmake --build build --config Release --target release-preflight
```

`package-check` verifies a consumer CMake project against the installed package.
Preflight checks release provenance attestation wiring and stages Conan and vcpkg recipe
drafts under `build/package-check/package-recipes`. For FetchContent, verify the
release source archive using the release archive checksum in the matching
`SHA256SUMS.txt` before building. See [artifact verification](docs/VERIFY_RELEASE.md).

For `ANOSECUREKIT_ENABLE_COVERAGE=ON` and `coverage-report`, see
[docs/COVERAGE.md](docs/COVERAGE.md). For `ANOSECUREKIT_BUILD_FUZZ`, see
[docs/FUZZING.md](docs/FUZZING.md). Additional references include
[docs/PUBLIC_API_POLICY.md](docs/PUBLIC_API_POLICY.md),
[docs/OPENSSL_POLICY.md](docs/OPENSSL_POLICY.md) and [docs/INTERNALS.md](docs/INTERNALS.md).

</details>

<details>
<summary>Release Surface Contract</summary>

Public claims are limited to the C++ APIs listed in Public API, CLI commands
listed in [docs/CLI.md](docs/CLI.md), the `SKT1`, `SKF1`, and `SKP1` formats,
and packaged CMake surfaces described here. `release-preflight` checks these
docs against public headers, CLI command usage, install/export/package
artifacts, release assets, and provenance files before release.

External audits and roadmap notes are handled through this contract. Items that
do not map to the C++ API, CLI, `SKT1`/`SKF1`/`SKP1`, CMake package, release
asset, or security-reporting surface are triage input, not implementation scope.
`docs/NEXT_WORK_QUEUE.md` records the canonical active work queue;
`docs/ROADMAP.md` is a compatibility entry point.

The source declares `project(... VERSION 1.0.0)`. The corresponding tag
would be `v1.0.0` after release approval. The release workflow can
produce artifact attestations for release assets and a release SPDX SBOM.
Consult [publication evidence](docs/RELEASE_AND_EVIDENCE_STATUS.md) for each tag.

The release notes source of truth is
[docs/RELEASE_NOTES.md](docs/RELEASE_NOTES.md). The release workflow extracts
exactly the matching `## vX.Y.Z` section and passes the reviewed file to both
`gh release create` and `gh release edit` with `--notes-file`. Generated release
notes are not used. Publication evidence must compare the resulting GitHub
Release body with that canonical section and must not claim exact parity when
they differ.

See the [release checklist](docs/RELEASE_CHECKLIST.md) and [maintenance queue](docs/NEXT_WORK_QUEUE.md).

</details>

## License

[Mozilla Public License 2.0](LICENSE) · [License policy](docs/LICENSE_POLICY.md)
