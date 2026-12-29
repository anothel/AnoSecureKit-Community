# SPDX-License-Identifier: MPL-2.0
"""Exercise the installed SDK version boundary with a real CMake consumer."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
CMAKE = os.environ.get("CMAKE_COMMAND", "cmake")

CONSUMER = """\
cmake_minimum_required(VERSION 3.20)
project(sdk_version_contract LANGUAGES CXX)

# A minimum (non-EXACT) request must not cross the major version boundary.
find_package(anosecurekit 0.4.1 QUIET CONFIG PATHS "${SDK_DIR}" NO_DEFAULT_PATH)
if(anosecurekit_FOUND OR NOT "1.0.0" IN_LIST anosecurekit_CONSIDERED_VERSIONS)
  message(FATAL_ERROR "The 0.4.1 request must consider and reject the 1.0.0 install")
endif()
find_package(anosecurekit 1.0.0 EXACT CONFIG REQUIRED PATHS "${SDK_DIR}" NO_DEFAULT_PATH)
if(NOT anosecurekit_VERSION STREQUAL "1.0.0")
  message(FATAL_ERROR "Unexpected package version: ${anosecurekit_VERSION}")
endif()

set(ANOSECUREKIT_EXPECTED_VERSION "1.0.0")
set(ANOSECUREKIT_EXPECTED_VERSION_MAJOR 1)
set(ANOSECUREKIT_EXPECTED_VERSION_MINOR 0)
set(ANOSECUREKIT_EXPECTED_VERSION_PATCH 0)
add_subdirectory("${CONSUMER_DIR}" consumer)
add_custom_target(run_consumer COMMAND anosecurekit_consumer DEPENDS anosecurekit_consumer)
"""


class InstalledVersion(unittest.TestCase):
    def run_checked(self, *args):
        result = subprocess.run(args, text=True, capture_output=True, timeout=300)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_package_selection_and_product_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prefix = root / "install"
            build = root / "build"
            self.run_checked(CMAKE, "-S", ROOT, "-B", build, "-DCMAKE_BUILD_TYPE=Release",
                             "-DBUILD_SHARED_LIBS=OFF", "-DANOSECUREKIT_BUILD_TESTS=OFF",
                             "-DANOSECUREKIT_BUILD_NUMBER=4527", "-DCMAKE_INSTALL_LIBDIR=lib",
                             f"-DCMAKE_INSTALL_PREFIX={prefix}")
            self.run_checked(CMAKE, "--build", build, "--config", "Release", "--parallel", "2",
                             "--target", "install")

            (root / "CMakeLists.txt").write_text(CONSUMER, encoding="utf-8")
            sdk = prefix / "lib/cmake/anosecurekit"
            self.run_checked(CMAKE, "-S", root, "-B", root / "probe", "-DCMAKE_BUILD_TYPE=Release",
                             f"-DSDK_DIR={sdk}", f"-DCONSUMER_DIR={ROOT / 'tests/consumer'}")
            self.run_checked(CMAKE, "--build", root / "probe", "--config", "Release",
                             "--target", "run_consumer")

            cli = prefix / "bin" / ("anosecurekit.exe" if os.name == "nt" else "anosecurekit")
            for option in ("--version", "version"):
                with self.subTest(option=option):
                    result = self.run_checked(cli, option)
                    self.assertEqual(result.stdout, "anosecurekit 1.0.0\n")
                    self.assertEqual(result.stderr, "")
