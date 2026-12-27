import json
from pathlib import Path
import unittest

from remetheon.research.assurance_record import (
    ResearchAssuranceError, record_digest, validate_record,
)


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "research_assurance_record_minimal.json"


class ResearchAssuranceRecordTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_minimal_example_is_valid_and_stable(self):
        clean = validate_record(self.record)
        self.assertEqual(clean, self.record)
        self.assertEqual(record_digest(clean), record_digest(self.record))
        self.assertEqual(len(record_digest(clean)), 64)

    def test_rejects_unknown_top_level_field(self):
        self.record["is_proven"] = True
        with self.assertRaises(ResearchAssuranceError):
            validate_record(self.record)

    def test_rejects_timezone_free_timestamp(self):
        self.record["created_at"] = "2026-12-26T00:00:00"
        with self.assertRaises(ResearchAssuranceError):
            validate_record(self.record)

    def test_rejects_claim_state_without_required_evidence(self):
        self.record["claim"]["lifecycle_state"] = "FORMALLY_VERIFIED"
        with self.assertRaises(ResearchAssuranceError):
            validate_record(self.record)

    def test_rejects_dangling_verification_reference(self):
        self.record["verification"].append({
            "check_id": "check-1", "check_type": "computation",
            "tool": "example", "tool_version": "1",
            "scope": "synthetic example", "result": "PASS",
            "input_artifacts": ["missing-artifact"], "output_artifacts": [],
        })
        with self.assertRaises(ResearchAssuranceError):
            validate_record(self.record)

    def test_rejects_transition_authority(self):
        self.record["governance"]["transition_authorized"] = True
        with self.assertRaises(ResearchAssuranceError):
            validate_record(self.record)

    def test_rejects_duplicate_artifact_ids(self):
        artifact = {
            "artifact_id": "a1", "kind": "source_snapshot",
            "sha256": "a" * 64, "media_type": "text/plain",
            "verification_status": "UNVERIFIED",
            "producer": {"kind": "tool", "id": "fixture"},
        }
        self.record["artifacts"] = [artifact, dict(artifact)]
        with self.assertRaises(ResearchAssuranceError):
            validate_record(self.record)


if __name__ == "__main__":
    unittest.main()
