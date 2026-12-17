<!-- SPDX-License-Identifier: MPL-2.0 -->

# Recover a file using the installed Community C++ SDK

This synthetic example is for the Community 0.4.1 candidate with the path-based verification APIs. It is not an installation or release attestation. Use only an independently trusted package and a private, access-controlled working directory. Confirm the selected revision, archive digest, compiler/ABI, architecture and actually loaded libraries against your trusted delivery record. A matching package version is not sufficient evidence of identity. Do not use the Community 0.4.1 verification calls with an older installed SDK that does not provide them, including Enterprise's currently pinned Community 0.4.0.

Create a standalone example directory containing these two files. The example uses a generated demo key and a fixed synthetic password and AAD, never production credentials. The input is only five synthetic bytes; this is not a large-file benchmark or a credential-management example.

CMakeLists.txt:

```cmake
cmake_minimum_required(VERSION 3.20)
project(sdk_recovery_example LANGUAGES CXX)
# Supply the actual independently admitted package config directory.
if(NOT IS_ABSOLUTE "${ADMITTED_CONFIG_DIR}")
  message(FATAL_ERROR "Absolute admitted config directory required")
endif()
if(NOT EXISTS "${ADMITTED_CONFIG_DIR}/anosecurekitConfig.cmake")
  message(FATAL_ERROR "Admitted config file missing")
endif()
set(anosecurekit_DIR "${ADMITTED_CONFIG_DIR}" CACHE PATH "" FORCE)
find_package(anosecurekit 0.4.1 EXACT CONFIG REQUIRED
  PATHS "${ADMITTED_CONFIG_DIR}" NO_DEFAULT_PATH)
file(REAL_PATH "${ADMITTED_CONFIG_DIR}/anosecurekitConfig.cmake" expected_config)
file(REAL_PATH "${anosecurekit_CONFIG}" resolved_config)
if(NOT resolved_config STREQUAL expected_config)
  message(FATAL_ERROR "Unexpected SDK config")
endif()
add_executable(sdk_recovery_example main.cpp)
target_compile_features(sdk_recovery_example PRIVATE cxx_std_20)
target_link_libraries(sdk_recovery_example PRIVATE anosecurekit::anosecurekit)
```

main.cpp:

```cpp
#include <anosecurekit/anosecurekit.hpp>
#include <array>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <map>
#include <utility>

namespace fs = std::filesystem;
namespace ask = anosecurekit;
constexpr std::array<char, 5> payload{'A', '\0', 'B', '\r', '\n'};

void require_original_bytes(const fs::path& path) {
    std::ifstream in(path, std::ios::binary);
    std::array<char, payload.size()> actual{};
    if (!in.read(actual.data(), static_cast<std::streamsize>(actual.size())) ||
        actual != payload) {
        throw std::runtime_error("byte comparison failed");
    }
    char extra{};
    if (in.get(extra) || !in.eof() || in.bad()) {
        throw std::runtime_error("unexpected length or read failure");
    }
}

// Tiny synthetic directory snapshot: exact file names and bytes.
std::map<fs::path, std::string> snapshot(const fs::path& dir) {
    std::map<fs::path, std::string> state;
    for (const auto& item : fs::directory_iterator(dir)) {
        if (!fs::is_regular_file(item.symlink_status())) {
            throw std::runtime_error("unexpected directory entry");
        }
        std::ifstream in(item.path(), std::ios::binary);
        if (!in) throw std::runtime_error("snapshot open failed");
        std::string contents;
        char ch{};
        while (in.get(ch)) contents.push_back(ch);
        if (!in.eof() || in.bad()) {
            throw std::runtime_error("snapshot read failed");
        }
        state.emplace(item.path().filename(), std::move(contents));
    }
    return state;
}

int main(int argc, char** argv) {
    try {
        // Supply an existing private directory; no hostile or shared writers.
        if (argc != 2 || !fs::is_directory(fs::path(argv[1]))) {
            throw std::runtime_error("private directory required");
        }
        const auto dir = fs::path(argv[1]) / ("sdk-demo-" + ask::random_token(16));
        if (!fs::create_directory(dir)) {
            throw std::runtime_error("fresh directory required");
        }
        const auto input = dir / "input.bin";
        {
            std::ofstream out(input, std::ios::binary);
            out.write(payload.data(), static_cast<std::streamsize>(payload.size()));
            out.close();
            if (!out) {
                throw std::runtime_error("input creation failed");
            }
        }
        require_original_bytes(input);

        const auto key = ask::generate_key();
        constexpr std::string_view demo_password = "synthetic-example-only";
        constexpr std::string_view demo_aad = "sdk-recovery-demo:v1";
        const auto password = std::as_bytes(
            std::span(demo_password.data(), demo_password.size()));
        const auto aad = std::as_bytes(
            std::span(demo_aad.data(), demo_aad.size()));

        const auto skf = dir / "example.skf";
        const auto raw_restore = dir / "restore-key.bin";
        ask::seal_file(input, skf, key, aad);
        const auto before_skf_verify = snapshot(dir);
        ask::verify_file(skf, key, aad);
        if (snapshot(dir) != before_skf_verify) {
            throw std::runtime_error("unexpected verify output");
        }
        ask::open_file(skf, raw_restore, key, aad);
        require_original_bytes(raw_restore);

        const auto skp = dir / "example.skp";
        const auto password_restore = dir / "restore-password.bin";
        ask::seal_file_with_password(input, skp, password, aad);
        const auto before_skp_verify = snapshot(dir);
        ask::verify_file_with_password(skp, password, aad);
        if (snapshot(dir) != before_skp_verify) {
            throw std::runtime_error("unexpected verify output");
        }
        ask::open_file_with_password(skp, password_restore, password, aad);
        require_original_bytes(password_restore);
        require_original_bytes(input);

        std::cout << "Both synthetic restores match the original.\n";
        return 0;
    } catch (const ask::error&) {
        std::cerr << "SDK operation failed; inspect private output state.\n";
        return 1;
    } catch (const std::exception&) {
        std::cerr << "Example or I/O failed; inspect private output state.\n";
        return 1;
    }
}
```

Before running CMake, admit the exact original archive, extracted package config and its transitive CMake/OpenSSL dependency scripts and compatible compiler/toolchain. The following commands are illustrative only; actual installation, compilation and execution require separate authorization. Use a fresh dedicated consumer build directory and the actual absolute verified directory containing anosecurekitConfig.cmake, not just a prefix search hint. No source/build-tree fallback, arbitrary package provider or dependency acquisition.

```sh
cmake -S . -B fresh-consumer-build -DADMITTED_CONFIG_DIR=/absolute/verified/config-directory -DCMAKE_BUILD_TYPE=Release
cmake --build fresh-consumer-build --config Release
```

Run the resulting example executable with one existing private directory path. The parent directory and build tree must be under authorized exclusive control; use a simple representable path for this example, not a claim of Unicode command-line support. For a single-config generator use CMAKE_BUILD_TYPE=Release; for a multi-config generator build and select the actual Release executable. Check resolved config/imported includes and link files before build; verify actual linked and runtime loader identity before executing. Reject unexpected paths, redirects or source/build-tree fallback. The example's explicit config selection and post-find check are consistency checks, not a sandbox or proof of trust: the trusted package and complete executable configuration/toolchain closure must already be admitted before CMake starts. The directory snapshots compare final file names and bytes immediately around each verify call; they do not prove absence of transient writes or metadata changes, so later independent verification must assess those where required. No production key, password or AAD is passed on the command line. A successful run reports only the synthetic comparison result. Each invocation uses a new directory; inspect and retain prior results, and remove only your own synthetic files according to local policy after review. The example's generated key is intentionally not retained and cannot be used to restore the example later in a new process.

Verify authenticates the complete input for that invocation without writing plaintext, but a later open authenticates what it actually reads. The path APIs refuse existing output destinations and manage publication; an error can occur after publication, so inspect the destination before retrying. Do not infer persistence or rollback from exit status. A caller-owned stream requires private staging and complete authentication plus successful producer/consumer completion before publication. Preserve originals and prior results, use fresh paths, and never silently switch credentials or formats. The sample's caller-owned demo credential objects are not a secure-memory or erasure guarantee. See [File recovery guide](FILE_RECOVERY_GUIDE.md) for custody, error handling and independent recovery.
