# SPDX-License-Identifier: MPL-2.0
"""Opt-in Linux integration with an installed CLI and GNU tar.

Run: python3 tests/cli/check_tar_receiver.py /absolute/path/to/anosecurekit
Requires Python 3.7+, GNU tar and private local scratch with O_TMPFILE and
hard links. Run on a trusted host. Only extract the fixed synthetic archive
generated below. This is not a general-purpose archive sandbox.

GNU tar writes to a private directory. The harness owns final publication.
With normal stdout a late CLI error can leave an apparently complete member
and a successful tar exit. With verified stdout a missing member can still
fail extraction after the CLI succeeds. Require both processes to succeed
before linking a fresh destination. This does not roll back streamed bytes
or establish durability, SDK behavior or deployment-specific app acceptance.
"""
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest


PAYLOAD = bytes(range(256)) * 3600


def archive():
    # The complete tar fits in record one. Extra zero padding forces another
    # encrypted record, so a successful extraction can precede a late CLI error.
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as writer:
        member = tarfile.TarInfo("payload")
        member.size = len(PAYLOAD)
        member.mode = 0o600
        writer.addfile(member, io.BytesIO(PAYLOAD))
    return buf.getvalue().ljust(1024 * 1024 + 10240, b"\0")


def deliver(command, tar, root, env, missing, destination):
    with tempfile.TemporaryDirectory(dir=root) as work:
        pending = Path(work) / "payload"
        # Ignore tar end markers to drain all padding through pipe EOF.
        receiver = [tar, "--extract", "--ignore-zeros", "--file=-", "--keep-old-files",
                    "--no-same-owner", "--no-same-permissions", "payload"]
        if missing:
            receiver.append("absent")
        with tempfile.TemporaryFile(dir=root) as diagnostics:
            with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=diagnostics, env=env) as producer:
                try:
                    result = subprocess.run(receiver, stdin=producer.stdout, cwd=work, env=env,
                                            capture_output=True, timeout=30)
                    producer.stdout.close()
                    producer.wait(timeout=30)
                finally:
                    if producer.poll() is None:
                        producer.kill()
            diagnostics.seek(0)
            cli_error = diagnostics.read()

        if result.stdout or set(Path(work).iterdir()) - {pending}:
            raise RuntimeError("unexpected receiver output")
        extracted = pending.read_bytes() if pending.exists() else None
        if producer.returncode == result.returncode == 0 and not cli_error and not result.stderr:
            os.link(pending, destination)
        return producer.returncode, result.returncode, extracted


class TarReceiver(unittest.TestCase):
    def exercise(self, password):
        with tempfile.TemporaryDirectory(prefix="ask-tar-") as directory:
            root = Path(directory).resolve()
            env = dict(os.environ, TMPDIR=str(root), LC_ALL="C")
            env.pop("TAR_OPTIONS", None)
            tar = shutil.which("tar")
            self.assertIsNotNone(tar)
            tar = str(Path(tar).resolve(strict=True))
            version = subprocess.check_output([tar, "--version"], timeout=10, env=env)
            self.assertIn(b"GNU tar", version)
            suffix = "-password" if password else ""
            cred = root / "credential"
            cred.write_bytes(b"synthetic password" if password else b"ab" * 32)
            options = ["--password-file" if password else "--key-file", cred,
                       "--aad-text", "tar-receiver"]
            packet = root / "packet"
            subprocess.run([CLI, "seal-file" + suffix, "--in", "-", "--out", packet, *options],
                           input=archive(), check=True, env=env, timeout=30)
            sealed = packet.read_bytes()
            broken = root / "truncated"
            broken.write_bytes(sealed[:-1])
            previous = root / "previous"
            previous.write_bytes(b"existing")
            expected = set(root.iterdir())

            for verified in (False, True):
                command = [CLI, "open-file" + suffix, "--out", "-", *options]
                if verified:
                    command.append("--verified-stdout")
                command.append("--in")
                fresh = root / "published"
                with self.subTest(verified=verified, case="missing member"):
                    self.assertEqual(deliver(command + [packet], tar, root, env, True, fresh),
                                     (0, 2, PAYLOAD))
                    self.assertEqual(set(root.iterdir()), expected)
                with self.subTest(verified=verified, case="late truncation"):
                    self.assertEqual(deliver(command + [broken], tar, root, env, False, fresh),
                                     (1, 2, None) if verified else (1, 0, PAYLOAD))
                    self.assertEqual(set(root.iterdir()), expected)
                with self.subTest(verified=verified, case="collision"):
                    with self.assertRaises(FileExistsError):
                        deliver(command + [packet], tar, root, env, False, previous)
                    self.assertEqual(previous.read_bytes(), b"existing")
                    self.assertEqual(set(root.iterdir()), expected)
                with self.subTest(verified=verified, case="retry"):
                    self.assertEqual(deliver(command + [packet], tar, root, env, False, fresh),
                                     (0, 0, PAYLOAD))
                    self.assertEqual(fresh.read_bytes(), PAYLOAD)
                    fresh.unlink()
                    self.assertEqual(set(root.iterdir()), expected)
                self.assertEqual(previous.read_bytes(), b"existing")
                self.assertEqual(packet.read_bytes(), sealed)
                self.assertEqual(broken.read_bytes(), sealed[:-1])

    def test_skf1(self):
        self.exercise(False)

    def test_skp1(self):
        self.exercise(True)


if __name__ == "__main__":
    if not sys.platform.startswith("linux") or len(sys.argv) != 2:
        sys.exit("usage on Linux: python3 check_tar_receiver.py /path/to/installed/anosecurekit")
    CLI = str(Path(sys.argv.pop()).resolve(strict=True))
    unittest.main(verbosity=2)
