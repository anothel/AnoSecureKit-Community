# SPDX-License-Identifier: MPL-2.0
"""Check the real cleanup scripts with a simulated Actions inventory."""
from pathlib import Path
import re
import shutil
import subprocess
import textwrap
import unittest

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github/workflows"


class CleanupPolling(unittest.TestCase):
    def setUp(self):
        self.scripts = []
        for filename, count in (("anosecurekit-ci.yml", 3), ("platform-compatibility.yml", 1)):
            text = (WORKFLOWS / filename).read_text(encoding="utf-8")
            blocks = re.findall(
                r"(?m)^      - name: Verify removal of temporary transfers\n"
                r"(?:        [^\n]+\n)*?        run: \|\n((?:          [^\n]+\n?)+)", text)
            self.assertEqual(len(blocks), count)
            self.scripts.extend(map(textwrap.dedent, blocks))

    def test_same_policy_in_all_jobs(self):
        self.assertEqual(len(set(self.scripts)), 1)

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "requires bash and jq")
    def test_inventory(self):
        for mode, expected in (("delayed", 0), ("remaining", 1), ("partial", 1),
                               ("unavailable", 1), ("unrelated", 0)):
            with self.subTest(mode=mode):
                stub = r"""
GITHUB_API_URL=https://example.invalid
GITHUB_REPOSITORY=org/repo
GITHUB_RUN_ID=123
GITHUB_RUN_ATTEMPT=1
TRANSFERS=$'first-1\nsecond-1'
elapsed=0
sleep() { elapsed=$((elapsed + $1)); }
curl() {
  case "$1" in
    -*) ;;
    *) return 1 ;;
  esac
  case "$mode" in
    partial) echo '{"total_count":2,"artifacts":[]}' ;;
    unavailable) return 22 ;;
    unrelated) echo '{"total_count":1,"artifacts":[{"name":"first-10"}]}' ;;
    delayed|remaining)
      if [[ "$mode" == delayed && "$elapsed" -ge 45 ]]; then
        echo '{"total_count":0,"artifacts":[]}'
      else
        echo '{"total_count":1,"artifacts":[{"name":"second-1"}]}'
      fi ;;
  esac
}
"""
                result = subprocess.run(["bash", "-c", "mode=" + mode + "\n" + stub + self.scripts[0]],
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, expected, result.stderr)
                if mode in ("remaining", "delayed"):
                    self.assertIn("remaining=1", result.stdout)
                if mode in ("partial", "unavailable"):
                    self.assertIn("inventory unavailable", result.stdout)
                if expected == 0:
                    self.assertIn("No matching transfers remain", result.stdout)
