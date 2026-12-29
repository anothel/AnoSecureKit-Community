# SPDX-License-Identifier: MPL-2.0
"""Check the package-check output before GitHub Actions uploads it."""

import argparse
import hashlib
import re
import stat
import sys
from pathlib import Path

MAX_CONFIG_BYTES = 64 * 1024
PACKAGE_NAME = "CPACK_PACKAGE_FILE_NAME"
SOURCE_NAME = "CPACK_SOURCE_PACKAGE_FILE_NAME"
ASSIGNMENT = re.compile(r'set\((CPACK_[A-Z0-9_]+) "((?:[^"\\\x00-\x1f]|\\[^\x00-\x1f])*)"\)')
STEM = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,198}[A-Za-z0-9]")
BRACKET_COMMENT = re.compile(r"#\[=*\[")
PROPERTIES_GUARD = "\nif(NOT CPACK_PROPERTIES_FILE)\n"
PROPERTIES_FOOTER = re.compile(
    r'  set\(CPACK_PROPERTIES_FILE "([^"\r\n]+)"\)\n'
    r"endif\(\)\n\n"
    r"if\(EXISTS \$\{CPACK_PROPERTIES_FILE\}\)\n"
    r"  include\(\$\{CPACK_PROPERTIES_FILE\}\)\n"
    r"endif\(\)\n*"
)
SUFFIXES = (".zip", ".tar.gz")


class ValidationError(Exception):
    pass


def is_redirected(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def read_identity(config, properties):
    try:
        info = config.lstat()
        if is_redirected(info) or not stat.S_ISREG(info.st_mode):
            raise ValidationError(f"Nonregular CPack configuration: {config.name}")
        with config.open("rb") as stream:
            content = stream.read(MAX_CONFIG_BYTES + 1)
    except OSError as error:
        raise ValidationError(f"Cannot read CPack configuration: {config.name}") from error
    if len(content) > MAX_CONFIG_BYTES:
        raise ValidationError(f"CPack configuration exceeds size limit: {config.name}")
    try:
        text = content.decode("utf-8").replace("\r\n", "\n")
    except UnicodeError as error:
        raise ValidationError(f"Invalid CPack configuration encoding: {config.name}") from error

    # Accept the generated set() lines and CMake's standard optional properties
    # footer. Other CMake commands could change or conditionally set the identity.
    assignments, guard, footer = text.partition(PROPERTIES_GUARD)
    if guard:
        match = PROPERTIES_FOOTER.fullmatch(footer)
        if not match or Path(match[1]) != properties:
            raise ValidationError(f"Unexpected CPack properties footer: {config.name}")

    identity = {}
    for line in assignments.split("\n"):
        if not line.strip() or (line.startswith("#") and not BRACKET_COMMENT.match(line)):
            continue
        match = ASSIGNMENT.fullmatch(line)
        if not match:
            raise ValidationError(f"Malformed CPack configuration: {config.name}")
        variable, value = match.groups()
        if variable in ("CPACK_PROPERTIES_FILE", "CPACK_PROJECT_CONFIG_FILE"):
            raise ValidationError(f"Unexpected CPack override setting: {config.name}")
        if variable in (PACKAGE_NAME, SOURCE_NAME):
            if variable in identity or not STEM.fullmatch(value):
                raise ValidationError(f"Invalid or ambiguous package identity: {config.name}")
            identity[variable] = value

    if identity.keys() != {PACKAGE_NAME, SOURCE_NAME}:
        raise ValidationError(f"Missing literal package identity: {config.name}")
    return identity[PACKAGE_NAME], identity[SOURCE_NAME]


def expected_archives(build):
    properties = build / "CPackProperties.cmake"
    try:
        properties.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValidationError("Unexpected CPack identity override: CPackProperties.cmake")

    binary, configured_source = read_identity(build / "CPackConfig.cmake", properties)
    source, declared_source = read_identity(build / "CPackSourceConfig.cmake", properties)
    if source != declared_source or source != configured_source:
        raise ValidationError("Inconsistent source package identity across CPack configurations")
    if binary.lower() == source.lower():
        raise ValidationError("Binary and source package identities collide")
    prefix = re.fullmatch(r"(anosecurekit-[0-9]+[.][0-9]+[.][0-9]+)-source", source)
    if not prefix or not re.fullmatch(re.escape(prefix[1]) + r"-(Linux|Windows)-[A-Za-z0-9_+.-]+", binary):
        raise ValidationError("Unsupported binary package identity")
    return {stem + suffix for stem in (binary, source) for suffix in SUFFIXES}


def require_directory(directory):
    info = directory.lstat()
    if is_redirected(info) or not stat.S_ISDIR(info.st_mode):
        raise ValidationError(f"Nonregular package directory: {directory.name}")


def validate(build):
    build = build.absolute()
    require_directory(build)
    expected = expected_archives(build)
    package_check = build / "package-check"
    artifact_directory = package_check / "artifacts"
    require_directory(package_check)
    require_directory(artifact_directory)

    found = set()
    file_ids = set()
    for path in artifact_directory.iterdir():
        # The upload patterns match direct children and exclude dotfiles.
        # Reject matching directories, which could otherwise upload descendants.
        # Check suffixes case-insensitively for Windows and case collisions.
        if path.name.startswith(".") or not path.name.lower().endswith(SUFFIXES):
            continue
        info = path.lstat()
        if is_redirected(info) or not stat.S_ISREG(info.st_mode):
            raise ValidationError("Nonregular package archive matched an upload filter")
        if path.name not in expected:
            raise ValidationError("Unexpected package archive matched an upload filter")
        if info.st_size == 0:
            raise ValidationError(f"Empty package archive: {path.name}")
        file_id = (info.st_dev, info.st_ino)
        if file_id in file_ids:
            raise ValidationError(f"Duplicate package archive file: {path.name}")
        file_ids.add(file_id)
        found.add(path.name)

    missing = expected - found
    if missing:
        raise ValidationError(f"Missing required package archives: {', '.join(sorted(missing))}")

    for name in sorted(found):
        digest = hashlib.sha256()
        size = 0
        with (artifact_directory / name).open("rb") as archive:
            for block in iter(lambda: archive.read(1024 * 1024), b""):
                size += len(block)
                digest.update(block)
        print(f"{name} bytes={size} sha256={digest.hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_directory", type=Path)
    args = parser.parse_args()
    try:
        validate(args.build_directory)
    except ValidationError as error:
        print(f"Package artifact validation failed: {error}", file=sys.stderr)
        return 1
    except OSError:
        print("Package artifact validation failed: cannot inspect package paths", file=sys.stderr)
        return 1
    print(f"Validated four required package archives (Python {sys.version.split()[0]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
