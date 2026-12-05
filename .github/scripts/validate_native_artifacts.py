# SPDX-License-Identifier: MPL-2.0
"""Validate the frozen binary replacement artifact before CI uploads it."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


BASELINE = "0cb8bda7b6d96a11bd83228321707f83d62daa4c"
MAX_EVIDENCE_BYTES = 64 * 1024
MAX_EXECUTABLE_BYTES = 64 * 1024 * 1024
MAX_CONSUMER_ENTRIES = 4096
MAX_CONSUMER_DEPTH = 32
UNIX_EXECUTABLE = Path("consumer/anosecurekit_consumer")
WINDOWS_EXECUTABLES = (
    Path("consumer/anosecurekit_consumer.exe"),
    Path("consumer/Release/anosecurekit_consumer.exe"),
)
EXECUTABLE_NAMES = {UNIX_EXECUTABLE.name, WINDOWS_EXECUTABLES[0].name}


class ValidationError(ValueError):
    pass


def reject_link(info):
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValidationError("symbolic links and reparse points are forbidden")


def check_directory(path):
    if not path.is_absolute() or ".." in path.parts:
        raise ValidationError("expected an absolute artifact path without parent traversal")
    for component in (*reversed(path.parents), path):
        info = component.lstat()
        reject_link(info)
        if not stat.S_ISDIR(info.st_mode):
            raise ValidationError("artifact ancestor is not a directory")


def read_blocks(path, limit):
    check_directory(path.parent)
    before = path.lstat()
    reject_link(before)
    if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= limit:
        raise ValidationError("expected a nonempty regular artifact file within its size limit")

    flags = os.O_RDONLY
    for flag in ("O_BINARY", "O_NOFOLLOW", "O_NONBLOCK"):
        flags |= getattr(os, flag, 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
            raise ValidationError("artifact file changed before reading")
        remaining = before.st_size
        while remaining:
            block = stream.read(min(remaining, 128 * 1024))
            if not block:
                raise ValidationError("artifact file was truncated during reading")
            remaining -= len(block)
            yield block
        check_directory(path.parent)
        after = path.lstat()
        reject_link(after)
        if not os.path.samestat(before, after) or (
            before.st_size, before.st_mtime_ns
        ) != (after.st_size, after.st_mtime_ns):
            raise ValidationError("artifact file changed during reading")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("duplicate key in evidence JSON")
        result[key] = value
    return result


def reject_constant(_value):
    raise ValidationError("nonstandard constant in evidence JSON")


def read_evidence(path, checkout_sha):
    data = b"".join(read_blocks(path, MAX_EVIDENCE_BYTES))
    try:
        evidence = json.loads(
            data.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant
        )
    except ValidationError:
        raise
    except (ValueError, RecursionError) as exc:
        raise ValidationError("evidence is not a valid UTF-8 JSON document") from exc
    if not isinstance(evidence, dict):
        raise ValidationError("evidence JSON must be an object")

    expected_fields = {
        "baseline": BASELINE,
        "candidate": checkout_sha,
        "baseline_run": "PASS",
        "replacement_run": "PASS",
        "missing_library_control": "failed as required",
    }
    for field, expected in expected_fields.items():
        if evidence.get(field) != expected:
            raise ValidationError(f"invalid evidence field: {field}")
    if not isinstance(evidence.get("platform"), str):
        raise ValidationError("invalid evidence field: platform")

    hashes = {}
    for field in ("consumer_sha256", "baseline_library_sha256", "replacement_library_sha256"):
        value = evidence.get(field)
        if not isinstance(value, str) or re.fullmatch(r"[0-9a-fA-F]{64}", value) is None:
            raise ValidationError(f"invalid evidence field: {field}")
        hashes[field] = value.lower()
    if hashes["baseline_library_sha256"] == hashes["replacement_library_sha256"]:
        raise ValidationError("baseline and replacement library hashes are identical")
    return hashes["consumer_sha256"]


def find_executable(root, runner_os):
    if runner_os == "Windows":
        allowed = {path.as_posix() for path in WINDOWS_EXECUTABLES}
    elif runner_os in ("Linux", "macOS"):
        allowed = {UNIX_EXECUTABLE.as_posix()}
    else:
        raise ValidationError("unsupported runner OS")

    pending = [(root / "consumer", 0)]
    seen = 0
    executable = None
    while pending:
        directory, depth = pending.pop()
        check_directory(directory)
        with os.scandir(directory) as entries:
            for entry in entries:
                seen += 1
                if seen > MAX_CONSUMER_ENTRIES:
                    raise ValidationError("consumer tree exceeds its entry limit")
                info = entry.stat(follow_symlinks=False)
                reject_link(info)
                path = Path(entry.path)
                if entry.name.casefold() in EXECUTABLE_NAMES:
                    candidate = path.relative_to(root).as_posix()
                    if candidate not in allowed or not stat.S_ISREG(info.st_mode):
                        raise ValidationError("unexpected consumer executable path or type")
                    if executable is not None:
                        raise ValidationError("multiple consumer executables")
                    executable = path
                elif stat.S_ISDIR(info.st_mode):
                    if depth >= MAX_CONSUMER_DEPTH:
                        raise ValidationError("consumer tree exceeds its depth limit")
                    pending.append((path, depth + 1))
    if executable is None:
        raise ValidationError("missing consumer executable")
    return executable


def validate_artifacts(root, runner_os, checkout_sha):
    expected_hash = read_evidence(root / "evidence.json", checkout_sha)
    executable = find_executable(root, runner_os)
    digest = hashlib.sha256()
    for block in read_blocks(executable, MAX_EXECUTABLE_BYTES):
        digest.update(block)
    if digest.hexdigest() != expected_hash:
        raise ValidationError("consumer SHA-256 mismatch")
    return executable.relative_to(root).as_posix()


def main():
    try:
        checkout_sha = subprocess.check_output(
            ["git", "rev-parse", "--verify", "HEAD"], text=True, timeout=10, stderr=subprocess.DEVNULL
        ).strip()
        if re.fullmatch(r"[0-9a-f]{40}", checkout_sha) is None:
            raise ValidationError("invalid Git checkout SHA")
        root = Path(os.environ["RUNNER_TEMP"]) / "binary-replacement"
        executable = validate_artifacts(root, os.environ["RUNNER_OS"], checkout_sha)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(f"executable={executable}\n")
    except ValidationError as exc:
        print(f"Native artifact validation failed: {exc}", file=sys.stderr)
        return 1
    except (OSError, subprocess.SubprocessError, KeyError):
        print("Native artifact validation failed: checkout, artifact, or output inaccessible", file=sys.stderr)
        return 1
    print(f"Validated evidence.json and {executable} for checkout {checkout_sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
