# SPDX-License-Identifier: MPL-2.0
"""Run with python3 test_restore.py /absolute/path/to/anosecurekit."""
from contextlib import ExitStack
import errno
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest

CLI = str(Path(sys.argv.pop(1)).resolve())
APP = str(Path(__file__).with_name("restore.py"))
DATA = bytes(range(256)) * 4097


class Receiver(unittest.TestCase):
    def exercise(self, password):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            plain = root / "input"
            sealed = root / "sealed"
            output = root / "복원 결과"
            secret = root / "secret"
            plain.write_bytes(DATA)
            secret.write_bytes(b"test-only" if password else b"01" * 32)
            auth = ["--password-file" if password else "--key-file", str(secret)]
            aad = ["--aad-text", "demo"]
            subprocess.run([CLI, "seal-file-password" if password else "seal-file",
                            "--in", plain, "--out", sealed, *auth, *aad], check=True, timeout=30)
            command = [sys.executable, APP, "--cli", CLI, "--input", str(sealed),
                       "--output", str(output), *auth, *aad]
            expected = set(root.iterdir())

            def run(args, code):
                result = subprocess.run(args, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertFalse(result.stdout)
                self.assertNotIn(secret.read_bytes(), result.stderr)
                return result.stderr

            empty = command.copy()
            empty[empty.index(str(secret))] = ""
            self.assertNotIn(b"Traceback", run(empty, 1))
            for name in ("", str(output) + "/", str(output) + "/."):
                ambiguous = command.copy()
                ambiguous[ambiguous.index(str(output))] = name
                run(ambiguous, 1)
            self.assertEqual(set(root.iterdir()), expected)

            # Missing stdout and stderr used to let staging reuse descriptor 2.
            def closed():
                os.close(1)
                os.close(2)
            subprocess.run(command, preexec_fn=closed, check=True, timeout=15)
            self.assertEqual(output.read_bytes(), DATA)
            output.unlink()
            read_fd, write_fd = os.pipe()
            try:
                os.set_blocking(write_fd, False)
                with self.assertRaises(BlockingIOError):
                    while True:
                        os.write(write_fd, bytes(4096))
                os.set_blocking(write_fd, True)
                subprocess.run(command, stderr=write_fd, check=True, timeout=15)
                self.assertTrue(os.get_blocking(write_fd))
                self.assertEqual(output.read_bytes(), DATA)
                output.unlink()
            finally:
                os.close(write_fd)
                os.close(read_fd)

            left, right = socket.socketpair()
            with left, right:
                left.setblocking(False)
                with self.assertRaises(BlockingIOError):
                    while True:
                        left.send(bytes(4096))
                left.setblocking(True)
                subprocess.run(command, stderr=left, check=True, timeout=15)
                self.assertEqual(output.read_bytes(), DATA)
                output.unlink()

            self.assertIn(b"published-bytes", run(command, 0))
            self.assertEqual(output.read_bytes(), DATA)
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            output.write_bytes(b"existing")
            run(command, 1)
            self.assertEqual(output.read_bytes(), b"existing")
            output.unlink()
            output.symlink_to(plain)
            run(command, 1)
            self.assertTrue(output.is_symlink())
            output.unlink()
            run(command[:-1] + ["different"], 1)
            self.assertEqual(set(root.iterdir()), expected)
            contents = sealed.read_bytes()
            for broken in [contents[:-1], contents + b"x", contents[:-1] + bytes([contents[-1] ^ 1])]:
                sealed.write_bytes(broken)
                run(command, 1)
                self.assertEqual(set(root.iterdir()), expected)
            sealed.unlink()
            os.mkfifo(sealed)
            for sig in (signal.SIGINT, signal.SIGTERM):
                with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
                    try:
                        self.assertTrue(select.select([p.stderr], [], [], 10)[0])
                        self.assertEqual(p.stderr.readline(), b"staged-bytes 0\n")
                        p.send_signal(sig)
                        out, err = p.communicate(timeout=10)
                        self.assertEqual((p.returncode, out, err), (130, b"", b"cancelled\n"))
                    finally:
                        if p.poll() is None:
                            p.kill()
                self.assertEqual(set(root.iterdir()), expected)

                # Linux permits opening a FIFO read/write without waiting for the CLI.
                # Keep its writer open and withhold the final tag byte through cancellation.
                with os.fdopen(os.open(sealed, os.O_RDWR | os.O_NONBLOCK), "wb", buffering=0) as fifo:
                    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
                        try:
                            self.assertTrue(select.select([p.stderr], [], [], 10)[0])
                            self.assertEqual(p.stderr.readline(), b"staged-bytes 0\n")
                            deadline = time.monotonic() + 20
                            pending = memoryview(contents)[:-1]
                            while pending:
                                self.assertIsNone(p.poll())
                                self.assertLess(time.monotonic(), deadline)
                                if select.select([], [fifo], [], 0.1)[1]:
                                    pending = pending[os.write(fifo.fileno(), pending):]
                            self.assertTrue(select.select([p.stderr], [], [], 10)[0])
                            progress = p.stderr.readline()
                            self.assertRegex(progress, rb"^staged-bytes [1-9][0-9]*\n$")
                            self.assertLess(int(progress.split()[1]), len(DATA))
                            self.assertEqual(set(root.iterdir()), expected)
                            p.send_signal(sig)
                            out, err = p.communicate(timeout=10)
                            self.assertEqual((p.returncode, out), (130, b""))
                            self.assertRegex(err, rb"^(?:staged-bytes [0-9]+\n)*cancelled\n$")
                        finally:
                            if p.poll() is None:
                                p.kill()
                self.assertEqual(set(root.iterdir()), expected)
            sealed.unlink()
            sealed.write_bytes(contents)
            run(command, 0)
            self.assertEqual(output.read_bytes(), DATA)
            self.assertEqual(plain.read_bytes(), DATA)

    @staticmethod
    def stop_receiver(proc):
        # The receiver blocks SIGTERM. Bound teardown even if its CLI stalls.
        try:
            if proc.returncode is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait(timeout=5)
        finally:
            proc.stdout.close()
            proc.stderr.close()

    def test_competing_publishers(self):
        # Keep both receivers staging until both CLIs have opened their inputs.
        with tempfile.TemporaryDirectory() as name, ExitStack() as stack:
            root = Path(name)
            key, output = root / "key", root / "result"
            key.write_bytes(b"01" * 32)
            payloads = [b"first", b"second"]
            readers, writers = [], []
            for i, data in enumerate(payloads):
                plain, sealed, pipe = (root / (s + str(i)) for s in ("plain", "sealed", "pipe"))
                plain.write_bytes(data)
                subprocess.run([CLI, "seal-file", "--in", plain, "--out", sealed,
                                "--key-file", key], check=True, timeout=30)
                os.mkfifo(pipe)
                proc = subprocess.Popen(
                    [sys.executable, APP, "--cli", CLI, "--input", pipe,
                     "--output", output, "--key-file", key],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
                stack.callback(self.stop_receiver, proc)
                readers.append(proc)
                deadline = time.monotonic() + 10
                while True:
                    try:
                        fd = os.open(pipe, os.O_WRONLY | os.O_NONBLOCK)
                        break
                    except OSError as exc:
                        if exc.errno != errno.ENXIO:
                            raise
                        self.assertIsNone(proc.poll())
                        self.assertLess(time.monotonic(), deadline)
                        time.sleep(0.01)
                writers.append((stack.enter_context(os.fdopen(fd, "wb", buffering=0)),
                                sealed.read_bytes()))
            expected = set(root.iterdir())
            self.assertFalse(output.exists())
            for writer, blob in writers:
                self.assertEqual(writer.write(blob), len(blob))
                writer.close()
            results = [p.communicate(timeout=15) for p in readers]
            codes = [p.returncode for p in readers]
            self.assertCountEqual(codes, [0, 1])
            self.assertIn(b"destination exists", results[codes.index(1)][1])
            self.assertEqual(output.read_bytes(), payloads[codes.index(0)])
            self.assertEqual(set(root.iterdir()), expected | {output})

    def test_skf1(self):
        self.exercise(False)

    def test_skp1(self):
        self.exercise(True)


if __name__ == "__main__":
    unittest.main()
