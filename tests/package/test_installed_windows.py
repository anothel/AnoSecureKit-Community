# SPDX-License-Identifier: MPL-2.0
"""Exercise the installed Windows test driver, without emulating a Win32 console."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

DRIVER = Path(__file__).with_name("check_installed_windows.cmake").resolve()


class InstalledWindows(unittest.TestCase):
    def run_checks(self, failure=""):
        with tempfile.TemporaryDirectory(prefix="installed package ") as temp:
            root = Path(temp)
            scripts = root / "tests" / "cli"
            scripts.mkdir(parents=True)
            package = root / "tests" / "package"
            package.mkdir()
            driver = shutil.copy(DRIVER, package)
            cli = root / "install" / "bin" / "anosecurekit.exe"
            cli.parent.mkdir(parents=True)
            cli.touch()
            (scripts / "check_cli.cmake").write_text("""
if(NOT ANOSECUREKIT_CLI STREQUAL "$ENV{EXPECTED_CLI}" OR
   NOT ANOSECUREKIT_EXPECTED_VERSION STREQUAL "1.0.0" OR
   NOT ANOSECUREKIT_KOREAN_PATHS_ONLY)
  message(FATAL_ERROR "Unexpected installed CLI arguments")
endif()
if("$ENV{FAIL_STEP}" STREQUAL "paths")
  message(FATAL_ERROR "Path test failed")
endif()
if("$ENV{FAIL_STEP}" STREQUAL "skip_paths")
  message(STATUS "NOT_RUN: Korean CLI paths passed for SKF1 and SKP1")
else()
  message(STATUS "Korean CLI paths passed for SKF1 and SKP1")
endif()
""", encoding="utf-8")
            (scripts / "check_windows_console.py").write_text("""
import os
import sys
if sys.argv[1:] != [os.environ["EXPECTED_CLI"]] or os.environ["FAIL_STEP"] == "console":
    sys.exit(1)
if os.environ["FAIL_STEP"] == "skip_console":
    print("NOT_RUN: PASS: native isolated Win32 console input, CP949 and UTF-8 round trips")
else:
    print("PASS: native isolated Win32 console input, CP949 and UTF-8 round trips")
""", encoding="utf-8")
            return subprocess.run(
                [os.environ.get("CMAKE_COMMAND", "cmake"), f"-DANOSECUREKIT_CLI_WORK_DIR={root.as_posix()}",
                 f"-DANOSECUREKIT_CLI={cli.as_posix()}", "-DANOSECUREKIT_EXPECTED_VERSION=1.0.0",
                 f"-DANOSECUREKIT_INSTALLED_WINDOWS_PYTHON={sys.executable}", "-P", str(driver)],
                cwd=root, env=dict(os.environ, EXPECTED_CLI=cli.as_posix(), FAIL_STEP=failure),
                text=True, capture_output=True, timeout=20)

    def test_both_checks_use_installed_cli(self):
        result = self.run_checks()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Korean CLI paths passed for SKF1 and SKP1", result.stdout)
        self.assertIn("CP949 and UTF-8 round trips", result.stdout)

    def test_failure_propagates(self):
        for step in ("paths", "console", "skip_paths", "skip_console"):
            with self.subTest(step=step):
                result = self.run_checks(step)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"Installed Windows {step.split('_')[-1]} check failed", result.stderr)
                self.assertNotIn("PASS:", result.stderr)
