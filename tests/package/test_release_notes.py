# SPDX-License-Identifier: MPL-2.0
"""Exercise the same version extractor that supplies GitHub Release bodies."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
NOTES = ROOT / "docs/RELEASE_NOTES.md"
EXTRACT = ROOT / "cmake/extract_release_notes.cmake"


class ReleaseNotes(unittest.TestCase):
    def extract(self, version):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "release.md"
            subprocess.run(
                [os.environ.get("CMAKE_COMMAND", "cmake"),
                 f"-DANOSECUREKIT_RELEASE_NOTES_FILE={NOTES}",
                 f"-DANOSECUREKIT_RELEASE_VERSION={version}",
                 f"-DANOSECUREKIT_RELEASE_NOTES_OUTPUT={output}",
                 "-P", str(EXTRACT)],
                check=True, capture_output=True, timeout=30,
            )
            return output.read_text(encoding="utf-8")

    def test_100_isolates_migration_and_build_identity(self):
        body = self.extract("1.0.0")
        self.assertTrue(body.startswith("## v1.0.0\n"))
        text = " ".join(body.split())
        for term in ("v0.4.1", "SameMajorVersion",
                     "find_package(anosecurekit 1.0.0 CONFIG REQUIRED)",
                     "1.0.0.4527", "SKT1", "SKF1", "SKP1", "OpenSSL 3.x",
                     "Linux", "Windows", "--verified-stdout"):
            self.assertIn(term, text)
        for term in ("## v0.4.1", "unpublished source version", "124/124"):
            self.assertNotIn(term, body)

    def test_041_excludes_internal_preparation_history(self):
        body = self.extract("0.4.1")
        self.assertTrue(body.startswith("## v0.4.1\n"))
        for term in ("unpublished source version", "124/124", "Release job was not run",
                     "Neither result authorizes", "## v0.4.0"):
            self.assertNotIn(term, body)
        history = NOTES.read_text(encoding="utf-8")
        for term in ("124/124", "44107964573", "44181886485"):
            self.assertNotIn(term, body)
            self.assertIn(term, history)

    def test_041_includes_upgrade_and_compatibility_guidance(self):
        body = " ".join(self.extract("0.4.1").split())
        for term in ("v0.4.0", "umask 022", "0644", "0600", "Upgrade", "existing files",
                     "no conversion or regeneration", "SKT1", "SKF1", "SKP1",
                     "OpenSSL 3.x", "--verified-stdout"):
            self.assertIn(term, body)


if __name__ == "__main__":
    unittest.main()
