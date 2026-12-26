# SPDX-License-Identifier: MPL-2.0
"""Opt-in Linux test: python3 check_gzip_receiver.py /path/to/exchange

Build tests/interop against an installed SDK. Use a trusted PATH with GNU gzip
and private scratch supporting hard links. Only the test receiver publishes.
Stopping a pipeline cannot revoke bytes it has already delivered.
"""
import gzip
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest


ENV = {"PATH": os.environ["PATH"], "LC_ALL": "C"}
DATA = bytes(range(256)) * 16385
AAD = "gzip-receiver"


def receive(command, decoder, stop):
    with subprocess.Popen(command, env=ENV, stdout=subprocess.PIPE) as sdk:
        try:
            with subprocess.Popen([decoder, "-dc"], stdin=sdk.stdout, env=ENV,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) as gz:
                sdk.stdout.close()
                try:
                    prefix = b""
                    if stop:
                        if not select.select([gz.stdout], [], [], 20)[0]:
                            raise TimeoutError("no receiver output")
                        prefix = os.read(gz.stdout.fileno(), 32768)
                        if not prefix or sdk.poll() is not None or gz.poll() is not None:
                            raise RuntimeError("expected live pipeline")
                        gz.kill()
                    rest, diagnostics = gz.communicate(timeout=30)
                finally:
                    if gz.poll() is None:
                        gz.kill()
            return sdk.wait(timeout=30), gz.returncode, prefix + rest, diagnostics
        finally:
            if sdk.poll() is None:
                sdk.kill()


class Receiver(unittest.TestCase):
    def exercise(self, fmt):
        decoder = shutil.which("gzip")
        self.assertIsNotNone(decoder)
        version = subprocess.check_output([decoder, "--version"], env=ENV, timeout=10)
        self.assertIn(b"Free Software Foundation", version)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw, packet, prior, final = [root / n for n in ("input", "packet", "prior", "final")]
            prior.write_bytes(b"existing")
            archive = gzip.compress(DATA, compresslevel=0)
            raw.write_bytes(archive)
            subprocess.run([EXE, "seal", fmt, raw, packet, AAD], env=ENV, check=True, timeout=30)
            original = packet.read_bytes()
            command = [EXE, "open-stream", fmt, packet, AAD]
            expected = {raw, packet, prior}
            for case in ("interrupt", "cancel-before-publish", "collision", "retry"):
                with self.subTest(case=case):
                    with tempfile.TemporaryDirectory(dir=root) as staging:
                        sdk, gz, data, diagnostics = receive(command, decoder, case == "interrupt")
                        with tempfile.NamedTemporaryFile(dir=staging, delete=False) as output:
                            pending = Path(output.name)
                            output.write(data)
                        self.assertEqual(pending.stat().st_mode & 0o077, 0)
                        if case == "interrupt":
                            self.assertEqual(gz, -signal.SIGKILL)
                            self.assertIn(sdk, (-signal.SIGPIPE, 4))
                            self.assertTrue(0 < len(data) < len(DATA))
                            self.assertTrue(DATA.startswith(data))
                        else:
                            self.assertEqual((sdk, gz, diagnostics), (0, 0, b""))
                            self.assertEqual(data, DATA)
                        if sdk == gz == 0 and case != "cancel-before-publish":
                            if case == "collision":
                                with self.assertRaises(FileExistsError):
                                    os.link(pending, prior)
                            else:
                                os.link(pending, final)
                    if case == "retry":
                        self.assertEqual(final.read_bytes(), DATA)
                        expected.add(final)
                    self.assertEqual(set(root.iterdir()), expected)
                    self.assertEqual(prior.read_bytes(), b"existing")
                    self.assertEqual(packet.read_bytes(), original)
                    self.assertEqual(raw.read_bytes(), archive)

    def test_skf1(self):
        self.exercise("SKF1")

    def test_skp1(self):
        self.exercise("SKP1")


if __name__ == "__main__":
    if not sys.platform.startswith("linux") or len(sys.argv) != 2:
        sys.exit("usage on Linux: python3 check_gzip_receiver.py /path/to/exchange")
    EXE = str(Path(sys.argv.pop()).resolve(strict=True))
    unittest.main(verbosity=2)
