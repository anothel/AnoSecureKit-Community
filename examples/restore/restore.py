# SPDX-License-Identifier: MPL-2.0
"""Linux receiver for the installed Community CLI. See README.md for trust assumptions."""
import argparse
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time


def progress_handle():
    # Acquire a distinct nonblocking pipe or terminal handle before staging.
    # Never change the caller's descriptor flags or reopen arbitrary log files.
    try:
        if stat.S_ISFIFO(os.fstat(2).st_mode) or os.isatty(2):
            return os.open("/proc/self/fd/2", os.O_WRONLY | os.O_NONBLOCK | os.O_NOCTTY)
        return None
    except OSError:
        return None


PROGRESS = progress_handle() if __name__ == "__main__" and sys.platform.startswith("linux") else None


def report(message):
    # A closed progress pipe must never change the publication verdict.
    try:
        if PROGRESS is not None:
            os.write(PROGRESS, (message + "\n").encode("ascii"))
    except OSError:
        pass


def restore(args):
    dest = Path(args.output)
    if (os.path.basename(args.output) in ("", ".", "..") or not Path(args.cli).is_absolute()
            or not args.input or args.key_file == "" or args.password_file == ""):
        raise ValueError
    command = [args.cli, "open-file-password" if args.password_file is not None else "open-file",
               "--in", str(Path(args.input).absolute()), "--out", "-"]
    if args.password_file is not None:
        command += ["--password-file", str(Path(args.password_file).absolute())]
    else:
        command += ["--key-file", str(Path(args.key_file).absolute())]
    if args.aad_text is not None:
        command += ["--aad-text", args.aad_text]

    stops = {signal.SIGINT, signal.SIGTERM}
    # This single-threaded command owns its signal mask until process exit.
    signal.pthread_sigmask(signal.SIG_BLOCK, stops)
    published = False

    def close(handle):
        try:
            os.close(handle)
        except OSError:
            if not published:
                raise
            report("already published: cleanup failed")

    directory = os.open(dest.parent, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        fd = os.open(".", os.O_TMPFILE | os.O_RDWR, 0o600, dir_fd=directory)
        try:
            with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=fd,
                                  stderr=subprocess.DEVNULL) as child:
                try:
                    last = -1
                    while child.poll() is None:
                        if signal.sigpending() & stops:
                            return 130
                        size = os.fstat(fd).st_size
                        if size != last:
                            report("staged-bytes " + str(size))
                            last = size
                        time.sleep(0.05)
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait()
            if signal.sigpending() & stops:
                return 130
            if child.returncode != 0:
                return 1
            os.fsync(fd)
            size = os.fstat(fd).st_size
            # Cancellation is accepted through this last check before the atomic link.
            if signal.sigpending() & stops:
                return 130
            os.link("/proc/self/fd/" + str(fd), dest.name, dst_dir_fd=directory,
                    follow_symlinks=True)
            published = True
            report("published-bytes " + str(size))
            return 0
        finally:
            close(fd)
    finally:
        close(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", required=True, help="absolute path to trusted anosecurekit")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--key-file")
    group.add_argument("--password-file")
    parser.add_argument("--aad-text", help="public AAD only, visible in process arguments")
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or not hasattr(os, "O_TMPFILE"):
        report("Linux anonymous staging required")
        return 1
    try:
        code = restore(args)
    except FileExistsError:
        report("destination exists")
        return 1
    except (OSError, ValueError):
        report("I/O error: check destination before retrying")
        return 1
    if code:
        report("cancelled" if code == 130 else "restore failed")
    return code


if __name__ == "__main__":
    sys.exit(main())
