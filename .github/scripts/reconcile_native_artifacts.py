# SPDX-License-Identifier: MPL-2.0
"""Reconcile supplied GitHub Actions artifact metadata using local JSON files.

The workflow-run file contains one GitHub Actions workflow-run response object.
The artifact-list file has this structure:

    {"pages": [{"page": 1, "next_page": null,
                "body": {"total_count": 2, "artifacts": [...]}}]}

Include every page of the same unfiltered run inventory in order, starting at
page 1. Each body is the API response. Record next_page from the response's
pagination metadata as an integer, or null if the response had no next link.
If the pagination metadata was not captured, do not supply an assumed null.
Each JSON file must be UTF-8 and at most 1 MiB. UTC times use YYYY-MM-DDTHH:MM:SS,
an optional fractional part of up to six digits, and Z or +00:00.

The JSON report uses exit 0 for PASS (accepted), 1 for FAIL (rejected), and 2
for UNKNOWN (a later attempt whose artifacts cannot be attributed). --help
prints usage and exits 2. No evidence is independently authenticated. PASS
does not establish archive-byte integrity, publisher authenticity, native
executable acceptance, or durable artifact preservation or restoration.
"""

import argparse
from datetime import datetime, timedelta
import json
import os
import re
import stat
import sys


ARTIFACT_NAMES = (
    "binary-replacement-ubuntu-latest",
    "binary-replacement-windows-latest",
)
MAX_JSON_BYTES = 1024 * 1024
WARNING_WINDOW = timedelta(days=7)
SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"sha256:[0-9a-fA-F]{64}")
REPOSITORY_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+")
# Enforce clock ranges before fromisoformat can normalize 24:00 to the next day.
UTC_TIME = re.compile(
    r"([0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9])"
    r"(\.[0-9]{1,6})?(?:Z|\+00:00)"
)


class Rejected(ValueError):
    """A rejection with a fixed report code."""


class ReportParser(argparse.ArgumentParser):
    def error(self, _message):
        # argparse errors can quote raw arguments, including file names.
        raise Rejected("invalid_arguments")

    def exit(self, status=0, message=None):
        super().exit(status or 2, message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Rejected("duplicate_json_key")
        result[key] = value
    return result


def reject_constant(_value):
    raise Rejected("invalid_json")


def read_json(path):
    nonblocking = getattr(os, "O_NONBLOCK", 0)
    try:
        with open(path, "rb", opener=lambda name, flags: os.open(name, flags | nonblocking)) as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise Rejected("evidence_inaccessible")
            if info.st_size > MAX_JSON_BYTES:
                raise Rejected("evidence_too_large")
            data = stream.read(MAX_JSON_BYTES + 1)
    except Rejected:
        raise
    except (OSError, ValueError):
        raise Rejected("evidence_inaccessible") from None
    if len(data) > MAX_JSON_BYTES:
        raise Rejected("evidence_too_large")
    try:
        return json.loads(
            data.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant
        )
    except Rejected:
        raise
    except (ValueError, RecursionError):
        raise Rejected("invalid_json") from None


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def positive_integer(value):
    return type(value) is int and value > 0


def matching_id(value, expected):
    return positive_integer(value) and value == expected


def expected_id(value):
    if re.fullmatch(r"[0-9]+", value) is None:
        raise Rejected("invalid_arguments")
    try:
        number = int(value)
    except ValueError:
        raise Rejected("invalid_arguments") from None
    if not positive_integer(number):
        raise Rejected("invalid_arguments")
    return number


def utc_timestamp(value, reason):
    matched = UTC_TIME.fullmatch(value) if isinstance(value, str) else None
    if matched is None:
        raise Rejected(reason)
    whole, fraction = matched.groups()
    # Six fractional digits work with datetime.fromisoformat on Python 3.7.
    fraction = (fraction or ".").ljust(7, "0")
    try:
        return datetime.fromisoformat(whole + fraction + "+00:00")
    except ValueError:
        raise Rejected(reason) from None


def verify_run(run, args):
    if not isinstance(run, dict):
        raise Rejected("invalid_workflow_run")
    if not matching_id(run.get("id"), args.run_id) or run.get("head_sha") != args.candidate_sha:
        raise Rejected("workflow_run_mismatch")
    repositories = [run.get("repository"), run.get("head_repository")]
    for repo in repositories:
        if not isinstance(repo, dict) or not matching_id(repo.get("id"), args.repository_id):
            raise Rejected("repository_mismatch")
    names = [repo["full_name"] for repo in repositories if "full_name" in repo]
    if names or args.repository_name is not None:
        if (
            len(names) != 2
            or not all(matches(REPOSITORY_NAME, name) for name in names)
            or names[0] != names[1]
            or (args.repository_name is not None and names[0] != args.repository_name)
        ):
            raise Rejected("repository_name_mismatch")
    if run.get("status") != "completed" or run.get("conclusion") != "success":
        raise Rejected("workflow_run_not_successful")
    if not matching_id(run.get("run_attempt"), args.run_attempt):
        raise Rejected("workflow_attempt_mismatch")


def complete_inventory(listing):
    if not isinstance(listing, dict) or set(listing) != {"pages"}:
        raise Rejected("incomplete_pagination")
    pages = listing["pages"]
    if not isinstance(pages, list) or not pages:
        raise Rejected("incomplete_pagination")
    artifacts = []
    total = None
    for page_number, page in enumerate(pages, 1):
        if not isinstance(page, dict) or set(page) != {"page", "next_page", "body"}:
            raise Rejected("incomplete_pagination")
        if not matching_id(page["page"], page_number):
            raise Rejected("incomplete_pagination")
        next_page = page["next_page"]
        if page_number == len(pages):
            if next_page is not None:
                raise Rejected("incomplete_pagination")
        elif not matching_id(next_page, page_number + 1):
            raise Rejected("incomplete_pagination")

        body = page["body"]
        if not isinstance(body, dict) or set(body) != {"total_count", "artifacts"}:
            raise Rejected("invalid_artifact_listing")
        count = body["total_count"]
        if type(count) is not int or count < 0 or (total is not None and count != total):
            raise Rejected("artifact_count_mismatch")
        total = count
        if not isinstance(body["artifacts"], list):
            raise Rejected("invalid_artifact_listing")
        if not body["artifacts"] and len(pages) > 1:
            raise Rejected("incomplete_pagination")
        artifacts.extend(body["artifacts"])
    if len(artifacts) != total:
        raise Rejected("artifact_count_mismatch")
    return artifacts


def verify_artifacts(artifacts, args, verified_at):
    seen_ids = set()
    expirations = {}
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            raise Rejected("invalid_artifact")
        name = artifact.get("name")
        if not isinstance(name, str) or name not in ARTIFACT_NAMES:
            raise Rejected("unexpected_artifact")
        if name in expirations:
            raise Rejected("duplicate_artifact_name")
        artifact_id = artifact.get("id")
        if not positive_integer(artifact_id):
            raise Rejected("invalid_artifact_id")
        if artifact_id in seen_ids:
            raise Rejected("duplicate_artifact_id")
        seen_ids.add(artifact_id)
        if not positive_integer(artifact.get("size_in_bytes")):
            raise Rejected("invalid_artifact_size")
        if not matches(DIGEST, artifact.get("digest")):
            raise Rejected("invalid_artifact_digest")
        if artifact.get("expired") is True:
            raise Rejected("expired_artifact")
        if artifact.get("expired") is not False:
            raise Rejected("invalid_expired_flag")
        expires_at = utc_timestamp(artifact.get("expires_at"), "invalid_expiry_timestamp")
        if expires_at <= verified_at:
            raise Rejected("expired_artifact")
        run = artifact.get("workflow_run")
        if (
            not isinstance(run, dict)
            or not matching_id(run.get("id"), args.run_id)
            or not matching_id(run.get("repository_id"), args.repository_id)
            or not matching_id(run.get("head_repository_id"), args.repository_id)
            or run.get("head_sha") != args.candidate_sha
            or ("run_attempt" in run and not matching_id(run["run_attempt"], args.run_attempt))
        ):
            raise Rejected("artifact_run_mismatch")
        expirations[name] = expires_at
    if len(expirations) != len(ARTIFACT_NAMES):
        raise Rejected("missing_artifact")
    return expirations


def reconciliation_report(status, reason=None, expirations=None, verified_at=None):
    report = {
        "schema_version": 1, "scope": "supplied_metadata_only",
        "status": status, "reason": reason, "artifacts": [], "warnings": [],
    }
    if expirations is not None:
        for name in ARTIFACT_NAMES:
            expires_at = expirations[name]
            report["artifacts"].append({
                "name": name, "expires_at": expires_at.isoformat().replace("+00:00", "Z"),
            })
            if expires_at - verified_at <= WARNING_WINDOW:
                report["warnings"].append({"name": name, "code": "expires_within_seven_days"})
    return report


def main(argv=None):
    parser = ReportParser(
        description="Offline reconciliation of supplied native CI metadata.",
        epilog="Exit 0: accepted. Exit 1: rejected. Exit 2: unknown attempt or help.",
        allow_abbrev=False,
    )
    parser.add_argument("--repository-id", required=True, type=expected_id)
    parser.add_argument("--repository-name", metavar="OWNER/REPO")
    parser.add_argument("--run-id", required=True, type=expected_id)
    parser.add_argument("--candidate-sha", required=True)
    parser.add_argument("--run-attempt", required=True, type=expected_id)
    parser.add_argument("--verified-at", required=True, metavar="UTC_TIMESTAMP")
    parser.add_argument("--workflow-run-json", required=True)
    parser.add_argument("--artifact-list-json", required=True)
    try:
        args = parser.parse_args(argv)
        if not matches(SHA, args.candidate_sha):
            raise Rejected("invalid_candidate_sha")
        if args.repository_name is not None and not matches(REPOSITORY_NAME, args.repository_name):
            raise Rejected("invalid_repository_name")
        verified_at = utc_timestamp(args.verified_at, "invalid_verification_timestamp")
        run = read_json(args.workflow_run_json)
        listing = read_json(args.artifact_list_json)
        verify_run(run, args)
        inventory = complete_inventory(listing)
        if args.run_attempt == 1:
            expirations = verify_artifacts(inventory, args, verified_at)
            report = reconciliation_report("PASS", expirations=expirations, verified_at=verified_at)
            exit_code = 0
        else:
            report = reconciliation_report("UNKNOWN", "ambiguous_artifact_attempt")
            exit_code = 2
    except Rejected as exc:
        report = reconciliation_report("FAIL", str(exc))
        exit_code = 1
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
