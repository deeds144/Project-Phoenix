#!/usr/bin/env python3
"""Node v0.1 claim-record validator for Project Phoenix.

Validates claim records (see SPEC.md) stored as JSON: a file may contain a
single record object or a JSON array of records.

Usage:
    python3 validator.py <file.json>   Validate the records in a file.
    python3 validator.py --demo        Validate the bundled examples.

Output is a per-record PASS/FAIL line with reasons for every failure.
Exit code is 0 if everything is valid (for --demo: if the valid examples
all pass and the invalid examples all fail, as designed), 1 otherwise.

Standard library only.
"""

import json
import sys
from pathlib import Path

# --- The spec, in code (SPEC.md is the normative document) -----------------

REQUIRED_FIELDS = ("id", "claim", "source", "confidence",
                   "epistemic_label", "seat", "status")

EPISTEMIC_LABELS = ("verified_fact", "framework_claim", "testimony",
                    "speculation", "inference")

STATUSES = ("filed", "promoted", "disputed", "corrected", "retracted")

# The only seat allowed to promote a claim into the accepted record.
HUMAN_COORDINATOR = "human-coordinator"

# Optional string fields, type-checked when present.
OPTIONAL_STRING_FIELDS = ("promoted_by", "timestamp", "notes", "supersedes")


def validate_record(record):
    """Return a list of error strings for one claim record ([] = valid)."""
    errors = []

    if not isinstance(record, dict):
        return ["record is not a JSON object"]

    # Required fields must be present.
    for field in REQUIRED_FIELDS:
        if field not in record:
            errors.append(f"missing required field: {field}")

    # Non-empty string fields.
    for field in ("id", "claim", "source", "seat"):
        if field in record:
            value = record[field]
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{field} must be a non-empty string")

    # Confidence: a real number in [0, 1]. JSON booleans are ints in
    # Python, so exclude them explicitly -- `true` is not a confidence.
    if "confidence" in record:
        conf = record["confidence"]
        if isinstance(conf, bool) or not isinstance(conf, (int, float)):
            errors.append("confidence must be a number between 0 and 1")
        elif not 0 <= conf <= 1:
            errors.append(f"confidence {conf} is out of range (must be 0-1)")

    # Epistemic label must be one of the spec's labels.
    if "epistemic_label" in record:
        label = record["epistemic_label"]
        if label not in EPISTEMIC_LABELS:
            errors.append(
                f"epistemic_label {label!r} is not a valid label "
                f"(allowed: {', '.join(EPISTEMIC_LABELS)})")

    # Status must be one of the spec's values.
    if "status" in record:
        status = record["status"]
        if status not in STATUSES:
            errors.append(
                f"status {status!r} is not a valid status "
                f"(allowed: {', '.join(STATUSES)})")

    # Optional string fields, when present, must be strings.
    for field in OPTIONAL_STRING_FIELDS:
        if field in record and not isinstance(record[field], str):
            errors.append(f"{field} must be a string")

    # disagrees_with, when present, must be a list of record-id strings.
    if "disagrees_with" in record:
        links = record["disagrees_with"]
        if (not isinstance(links, list)
                or any(not isinstance(x, str) for x in links)):
            errors.append("disagrees_with must be a list of record-id strings")

    # --- The promotion rule (SPEC.md section 4) ---
    # Only the human coordinator may promote a claim into the record.
    status = record.get("status")
    promoted_by = record.get("promoted_by")
    if status == "promoted":
        if promoted_by is None:
            errors.append(
                "status is 'promoted' but promoted_by is missing "
                "(promotion requires the human coordinator)")
        elif promoted_by != HUMAN_COORDINATOR:
            errors.append(
                f"promoted_by {promoted_by!r} is not the human coordinator "
                "-- only the human coordinator may promote a claim")
    elif promoted_by is not None:
        errors.append(
            "promoted_by is present but status is not 'promoted' "
            "(promotion metadata may not appear on an unpromoted record)")

    return errors


def load_records(path):
    """Load a JSON file and return its records as a list.

    Accepts a single record object or a JSON array of records.
    Raises ValueError with a readable message on any load problem.
    """
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"cannot read file: {exc.strerror or exc}")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc}")
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return data
    raise ValueError("top-level JSON must be a record object or a list of records")


def report(records, label):
    """Print a PASS/FAIL line per record; return the number of failures."""
    failures = 0
    for i, record in enumerate(records, start=1):
        errors = validate_record(record)
        rid = record.get("id", f"#{i}") if isinstance(record, dict) else f"#{i}"
        if errors:
            failures += 1
            print(f"[{label}] record {rid}: FAIL")
            for err in errors:
                print(f"    - {err}")
        else:
            print(f"[{label}] record {rid}: PASS")
    return failures


def validate_file(path):
    """Validate one file; print results; return a process exit code."""
    try:
        records = load_records(path)
    except ValueError as exc:
        print(f"error: {exc}")
        return 1
    if not records:
        print(f"[{path}] no records found")
        return 1
    failures = report(records, path)
    print(f"[{path}] {len(records) - failures}/{len(records)} records valid")
    return 0 if failures == 0 else 1


def run_demo():
    """Validate the bundled examples.

    The valid examples must all PASS and the invalid examples must all
    FAIL (each for the reason its file documents). Exit 0 iff both hold.
    """
    here = Path(__file__).resolve().parent
    valid_path = here / "examples" / "valid_examples.json"
    invalid_path = here / "examples" / "invalid_examples.json"
    ok = True

    print("== Valid examples (all must PASS) ==")
    try:
        valid_records = load_records(valid_path)
        if report(valid_records, "valid") != 0:
            ok = False
    except ValueError as exc:
        print(f"error: {exc}")
        ok = False

    print()
    print("== Invalid examples (all must FAIL) ==")
    try:
        invalid_records = load_records(invalid_path)
        # For the invalid file, a record that PASSES is the failure.
        unexpected_passes = 0
        for i, record in enumerate(invalid_records, start=1):
            errors = validate_record(record)
            rid = record.get("id", f"#{i}") if isinstance(record, dict) else f"#{i}"
            if errors:
                print(f"[invalid] record {rid}: FAIL (as expected)")
                for err in errors:
                    print(f"    - {err}")
            else:
                unexpected_passes += 1
                print(f"[invalid] record {rid}: PASS (UNEXPECTED -- should fail)")
        if unexpected_passes:
            ok = False
    except ValueError as exc:
        print(f"error: {exc}")
        ok = False

    print()
    print("demo:", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv):
    if len(argv) == 2 and argv[1] == "--demo":
        return run_demo()
    if len(argv) == 2 and not argv[1].startswith("-"):
        return validate_file(argv[1])
    print(__doc__.strip())
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
