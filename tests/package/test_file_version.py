# SPDX-License-Identifier: MPL-2.0
"""Keep the public version independent of the binary build number."""

import os
from pathlib import Path
import subprocess
import unittest

MODULE = Path(__file__).resolve().parents[2] / "cmake/file_version.cmake"


class FileVersion(unittest.TestCase):
    def configure(self, number=None, run=None):
        env = os.environ.copy()
        env.pop("GITHUB_ACTIONS", None)
        env.pop("GITHUB_RUN_NUMBER", None)
        if run is not None:
            env.update(GITHUB_ACTIONS="true", GITHUB_RUN_NUMBER=run)
        args = [env.get("CMAKE_COMMAND", "cmake"), "-DPROJECT_VERSION=1.0.0",
                "-DPROJECT_VERSION_MAJOR=1", "-DPROJECT_VERSION_MINOR=0",
                "-DPROJECT_VERSION_PATCH=0"]
        if number is not None:
            args.append(f"-DANOSECUREKIT_BUILD_NUMBER={number}")
        return subprocess.run(args + ["-P", str(MODULE)], env=env, text=True,
                              capture_output=True, timeout=15)

    def test_build_number(self):
        for number, run, expected in [(None, None, "0"), (None, "4527", "4527"),
                                      ("65535", None, "65535"), ("9", "10", "9")]:
            with self.subTest(number=number, run=run):
                result = self.configure(number, run)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"file version: 1.0.0.{expected}\n", result.stdout)

    def test_reject_invalid_values(self):
        for value in ["", "-1", "01", "1.2", "65536", "12345678901234567890",
                      "A", "1;2", " 1", "1\n2"]:
            with self.subTest(number=value):
                result = self.configure(value)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ANOSECUREKIT_BUILD_NUMBER", result.stderr)
        # CMake strips trailing spaces from -D values before evaluation.
        for run in ["", "1 ", "65536"]:
            self.assertNotEqual(self.configure(run=run).returncode, 0)
