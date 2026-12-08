#!/usr/bin/env python3
"""Tests for the Node v0.1 claim-record validator.

Run with:  python3 -m unittest test_validator -v
       or:  python3 test_validator.py

Covers: the bundled valid examples, each invalid case, the type/range
rules, and the promotion-authority rule (SPEC.md section 4).
"""

import json
import unittest
from pathlib import Path

from validator import validate_record, load_records

HERE = Path(__file__).resolve().parent


def base_record(**overrides):
    """A minimal valid record, with any fields overridden."""
    record = {
        "id": "claim-test",
        "claim": "The Nile is the longest river in Africa.",
        "source": "Sample geography reference",
        "confidence": 0.8,
        "epistemic_label": "verified_fact",
        "seat": "seat-a",
        "status": "filed",
    }
    record.update(overrides)
    return record


class TestValidRecords(unittest.TestCase):
    def test_minimal_record_passes(self):
        self.assertEqual(validate_record(base_record()), [])

    def test_bundled_valid_examples_all_pass(self):
        records = load_records(HERE / "examples" / "valid_examples.json")
        self.assertGreaterEqual(len(records), 3)
        for record in records:
            self.assertEqual(validate_record(record), [],
                             f"valid example {record.get('id')} failed")

    def test_every_label_and_status_accepted(self):
        for label in ("verified_fact", "framework_claim", "testimony",
                      "speculation", "inference"):
            self.assertEqual(
                validate_record(base_record(epistemic_label=label)), [])
        for status in ("filed", "disputed", "corrected", "retracted"):
            self.assertEqual(validate_record(base_record(status=status)), [])

    def test_confidence_boundaries_pass(self):
        self.assertEqual(validate_record(base_record(confidence=0)), [])
        self.assertEqual(validate_record(base_record(confidence=1)), [])


class TestInvalidRecords(unittest.TestCase):
    def test_bundled_invalid_examples_all_fail(self):
        records = load_records(HERE / "examples" / "invalid_examples.json")
        self.assertGreaterEqual(len(records), 2)
        for record in records:
            self.assertNotEqual(validate_record(record), [],
                                f"invalid example {record.get('id')} passed")

    def test_confidence_out_of_range(self):
        errors = validate_record(base_record(confidence=1.4))
        self.assertTrue(any("out of range" in e for e in errors))
        errors = validate_record(base_record(confidence=-0.1))
        self.assertTrue(any("out of range" in e for e in errors))

    def test_confidence_must_be_a_number(self):
        errors = validate_record(base_record(confidence="high"))
        self.assertTrue(any("confidence must be a number" in e for e in errors))

    def test_confidence_boolean_rejected(self):
        # JSON true parses to Python True, which is an int subclass --
        # the validator must still refuse it as a confidence value.
        errors = validate_record(base_record(confidence=True))
        self.assertTrue(any("confidence must be a number" in e for e in errors))

    def test_missing_required_fields(self):
        for field in ("id", "claim", "source", "confidence",
                      "epistemic_label", "seat", "status"):
            record = base_record()
            del record[field]
            errors = validate_record(record)
            self.assertTrue(
                any(f"missing required field: {field}" in e for e in errors),
                f"deleting {field} was not reported")

    def test_empty_strings_rejected(self):
        for field in ("id", "claim", "source", "seat"):
            errors = validate_record(base_record(**{field: "  "}))
            self.assertTrue(
                any(f"{field} must be a non-empty string" in e for e in errors))

    def test_invalid_epistemic_label(self):
        errors = validate_record(base_record(epistemic_label="absolute_truth"))
        self.assertTrue(any("not a valid label" in e for e in errors))

    def test_invalid_status(self):
        errors = validate_record(base_record(status="accepted"))
        self.assertTrue(any("not a valid status" in e for e in errors))

    def test_record_must_be_an_object(self):
        self.assertNotEqual(validate_record(["not", "an", "object"]), [])
        self.assertNotEqual(validate_record("just a string"), [])

    def test_disagrees_with_must_be_list_of_strings(self):
        errors = validate_record(base_record(disagrees_with="claim-0009"))
        self.assertTrue(any("disagrees_with" in e for e in errors))


class TestPromotionRule(unittest.TestCase):
    """SPEC.md section 4: only the human coordinator may promote."""

    def test_coordinator_promotion_passes(self):
        record = base_record(status="promoted",
                             promoted_by="human-coordinator")
        self.assertEqual(validate_record(record), [])

    def test_promotion_without_promoted_by_fails(self):
        errors = validate_record(base_record(status="promoted"))
        self.assertTrue(any("promoted_by is missing" in e for e in errors))

    def test_seat_cannot_promote(self):
        errors = validate_record(base_record(status="promoted",
                                             promoted_by="seat-a"))
        self.assertTrue(any("only the human coordinator may promote" in e
                            for e in errors))

    def test_promoted_by_on_unpromoted_record_fails(self):
        errors = validate_record(base_record(
            status="filed", promoted_by="human-coordinator"))
        self.assertTrue(any("status is not 'promoted'" in e for e in errors))


class TestLoading(unittest.TestCase):
    def test_single_object_file_loads_as_one_record(self):
        path = HERE / "examples" / "valid_examples.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(load_records(path)), len(data))


if __name__ == "__main__":
    unittest.main()
