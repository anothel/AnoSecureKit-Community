# SPDX-License-Identifier: MPL-2.0
"""Linux installed CLI: interrupt staging or stop receiving after delivery starts."""
import os
from pathlib import Path
import select
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest


CLI = str(Path(sys.argv.pop(1)).resolve(strict=True))
DATA = bytes(range(256)) * 4097  # One complete record plus a short second record.


class InstalledDelivery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="ask-delivery-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root / "stage"
        self.stage.mkdir()
        self.env = dict(os.environ, TMPDIR=str(self.stage))
        self.previous = self.root / "previous"
        self.previous.write_bytes(b"prior publication")
        self.pending = self.root / "private"
        self.fresh = self.root / "fresh"

    def receive(self, producer_ok, receiver_ok):
        # This synthetic receiver owns publication, including discard on failure.
        if producer_ok and receiver_ok:
            os.link(self.pending, self.fresh)
        self.pending.unlink()

    def cancel_staging(self, command, packet):
        # Hold back the last tag byte and keep stdin open. Observe a real staged
        # record before sending SIGTERM instead of relying on a startup delay.
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=self.env) as child:
            try:
                deadline = time.monotonic() + 20
                remaining = memoryview(packet)[:-1]
                os.set_blocking(child.stdin.fileno(), False)
                while remaining:
                    self.assertIsNone(child.poll())
                    self.assertLess(time.monotonic(), deadline)
                    if select.select([], [child.stdin], [], 0.1)[1]:
                        remaining = remaining[os.write(child.stdin.fileno(), remaining):]

                descriptors = Path("/proc") / str(child.pid) / "fd"
                while not self.staged_record(descriptors):
                    self.assertIsNone(child.poll())
                    self.assertLess(time.monotonic(), deadline, "no anonymous record observed")
                    time.sleep(0.01)
                child.terminate()
                child.wait(timeout=10)
                self.assertEqual(child.returncode, -signal.SIGTERM)
                self.assertEqual(child.stdout.read(), b"")
            finally:
                if child.poll() is None:
                    child.kill()

    def staged_record(self, descriptors):
        for fd in descriptors.iterdir():
            try:
                info = fd.stat()
                path = Path(os.readlink(fd))
            except FileNotFoundError:
                continue
            if (path.parent == self.stage and stat.S_ISREG(info.st_mode)
                    and info.st_nlink == 0 and info.st_size > 0):
                return True
        return False

    def interrupt_delivery(self, command):
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              env=self.env, bufsize=0) as child:
            try:
                self.assertTrue(select.select([child.stdout], [], [], 20)[0])
                prefix = child.stdout.read(4096)
                self.assertGreater(len(prefix), 0)
                self.assertEqual(prefix, DATA[:len(prefix)])
                self.pending.write_bytes(prefix)
                child.stdout.close()
                child.wait(timeout=10)
                self.assertEqual(child.returncode, 1)
                self.assertEqual(child.stderr.read(), b"failed to write stdout\n")
                self.receive(child.returncode == 0, False)
            finally:
                if child.poll() is None:
                    child.kill()

    def exercise(self, suffix, cancel):
        password = self.root / "password"
        password.write_bytes(b"synthetic delivery test")
        credential = ["--password-file", str(password)] if suffix else ["--key-hex", "01" * 32]
        options = [*credential, "--aad-text", "delivery"]
        packet = self.root / "packet"
        subprocess.run([CLI, "seal-file" + suffix, "--in", "-", "--out", str(packet), *options],
                       input=DATA, check=True, env=self.env, timeout=20)
        command = [CLI, "open-file" + suffix, "--verified-stdout", "--out", "-", *options, "--in"]
        if cancel:
            self.cancel_staging([*command, "-"], packet.read_bytes())
        else:
            self.interrupt_delivery([*command, str(packet)])

        self.assertEqual(list(self.stage.iterdir()), [])
        self.assertFalse(self.pending.exists())
        self.assertFalse(self.fresh.exists())
        self.assertEqual(self.previous.read_bytes(), b"prior publication")

        with self.pending.open("xb") as sink:
            result = subprocess.run([*command, str(packet)], stdout=sink, stderr=subprocess.PIPE,
                                    env=self.env, timeout=20)
        self.receive(result.returncode == 0, not result.stderr)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(self.fresh.read_bytes(), DATA)
        self.assertFalse(self.pending.exists())
        self.assertEqual(self.previous.read_bytes(), b"prior publication")
        self.assertEqual(list(self.stage.iterdir()), [])

    def test_skf1_cancel_staging(self):
        self.exercise("", True)

    def test_skp1_cancel_staging(self):
        self.exercise("-password", True)

    def test_skf1_interrupt_delivery(self):
        self.exercise("", False)

    def test_skp1_interrupt_delivery(self):
        self.exercise("-password", False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
