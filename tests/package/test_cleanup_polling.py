# SPDX-License-Identifier: MPL-2.0
"""Check the real cleanup scripts with a simulated Actions inventory."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import textwrap
import unittest

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github/workflows"

# Match curl's output file and metadata write-out. No network or real sleeps.
STUB = r"""
GITHUB_API_URL=https://example.invalid
GITHUB_REPOSITORY=org/repo
GITHUB_RUN_ID=123
GITHUB_RUN_ATTEMPT=1
TRANSFERS=$'first-1\nsecond-1'
elapsed=0
sleep() { elapsed=$((elapsed + $1)); }
date() { echo $((1700000000 + elapsed)); }
curl() {
  local out=/dev/stdout fmt= meta='200;;;' body='{"total_count":0,"artifacts":[]}'
  while (($#)); do
    case "$1" in
      --output|-o) out=$2; shift ;;
      --write-out|-w) fmt=$2; shift ;;
    esac
    shift
  done
  echo "request-at=$elapsed" >&2
  case "$mode" in
    partial) body='{"total_count":2,"artifacts":[]}' ;;
    malformed) body='{"total_count":1,"artifacts":[{}]}' ;;
    empty) body='' ;;
    multiple) body="$body $body" ;;
    unavailable) return 22 ;;
    unrelated) body='{"total_count":1,"artifacts":[{"name":"first-10"}]}' ;;
    delayed|remaining)
      if [[ "$mode" == remaining || "$elapsed" -lt 45 ]]; then
        body='{"total_count":1,"artifacts":[{"name":"second-1"}]}'
      fi ;;
    forbidden|retry|reset|over-budget|oversized|bad-header|denied)
      if ((elapsed == 0)) || [[ "$mode" == forbidden ]]; then
        body='private-response'
        case "$mode" in
          forbidden) meta='403;;;' ;;
          retry) meta='429;09;3;1700001200' ;;
          reset) meta='403;5;0;1700000070' ;;
          over-budget) meta='403;;0;1700001200' ;;
          oversized) meta='429;123456789012345678901234;;' ;;
          bad-header) meta='403;private-header;private-header;private-header' ;;
          denied) meta='403;;;' ; body='{"total_count":0,"artifacts":[]}' ;;
        esac
      fi ;;
  esac
  echo "$body" > "$out"
  if [[ -n "$fmt" ]]; then
    [[ "$fmt" == '%{response_code};%header{retry-after};%header{x-ratelimit-remaining};%header{x-ratelimit-reset}' ]] || return 2
    echo "$meta"
  fi
}
"""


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

    def run_inventory(self, mode):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                ["bash", "-c", "mode=" + mode + "\n" + STUB + self.scripts[0]],
                capture_output=True, text=True, timeout=10, env=dict(os.environ, TMPDIR=temp))
            self.assertEqual(list(Path(temp).iterdir()), [])
        return result

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "requires bash and jq")
    def test_inventory(self):
        for mode, expected in (("delayed", 0), ("remaining", 1), ("partial", 1),
                               ("malformed", 1), ("empty", 1), ("multiple", 1),
                               ("unavailable", 1), ("unrelated", 0)):
            with self.subTest(mode=mode):
                result = self.run_inventory(mode)
                self.assertEqual(result.returncode, expected, result.stderr)
                if mode in ("remaining", "delayed"):
                    self.assertIn("remaining=1", result.stdout)
                if mode in ("partial", "unavailable", "malformed", "empty", "multiple"):
                    self.assertIn("inventory unavailable", result.stdout)
                if expected == 0:
                    self.assertIn("No matching transfers remain", result.stdout)
                if mode == "remaining":
                    self.assertEqual(re.findall(r"request-at=(\d+)", result.stderr),
                                     ["0", "3", "13", "33", "63", "108"])

    @unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "requires bash and jq")
    def test_http_backoff(self):
        for mode, status, times, expected in (
            ("forbidden", 403, [0, 60, 180], 1),
            ("retry", 429, [0, 9], 0),
            ("reset", 403, [0, 71], 0),
            ("over-budget", 403, [0], 1),
            ("oversized", 429, [0], 1),
            ("bad-header", 403, [0, 60], 0),
            ("denied", 403, [0, 60], 0),
        ):
            with self.subTest(mode=mode):
                result = self.run_inventory(mode)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertIn(f"http={status}", result.stdout)
                self.assertEqual([int(t) for t in re.findall(r"request-at=(\d+)", result.stderr)], times)
                self.assertNotIn("private-", result.stdout + result.stderr)
                self.assertEqual("No matching transfers remain" in result.stdout, expected == 0)
