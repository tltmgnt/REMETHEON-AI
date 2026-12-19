import unittest
from hashlib import sha256
from remetheon.research.evidence_engine import EvidenceEngineError, EvidenceSnapshot, EvidenceVerificationEngine

class EvidenceVerificationEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = EvidenceVerificationEngine()

    def snapshot(self, evidence_id, content=b"source text", uri="https://example.org/paper"):
        return EvidenceSnapshot(evidence_id, uri, "text/plain", content, "2026-12-19T12:00:00Z")

    def test_capture_fingerprints_exact_bytes(self):
        record = self.engine.capture(self.snapshot("v1"))
        self.assertEqual(record["sha256"], sha256(b"source text").hexdigest())
        self.assertEqual(record["byte_length"], 11)

    def test_versions_compare_content_and_source(self):
        self.engine.capture(self.snapshot("v1"))
        self.engine.capture(self.snapshot("v2", b"revised source"))
        result = self.engine.compare("v1", "v2")
        self.assertTrue(result["same_source_uri"])
        self.assertFalse(result["same_content"])

    def test_identical_bytes_are_detected(self):
        self.engine.capture(self.snapshot("v1"))
        self.engine.capture(self.snapshot("v2"))
        self.assertTrue(self.engine.compare("v1", "v2")["same_content"])

    def test_duplicate_version_rejected(self):
        self.engine.capture(self.snapshot("v1"))
        with self.assertRaises(EvidenceEngineError):
            self.engine.capture(self.snapshot("v1"))

    def test_disallowed_uri_and_oversized_content_rejected(self):
        with self.assertRaises(EvidenceEngineError):
            self.engine.capture(self.snapshot("file1", uri="file:///etc/passwd"))
        with self.assertRaises(EvidenceEngineError):
            self.engine.capture(self.snapshot("large", b"x" * (4 * 1024 * 1024 + 1)))

    def test_assessment_requires_known_version_and_reviewer(self):
        with self.assertRaises(EvidenceEngineError):
            self.engine.assess("missing", reviewer="R", reviewed_at="now",
                               relevance="RELEVANT", scope="scope", limitations="")
        self.engine.capture(self.snapshot("v1"))
        with self.assertRaises(EvidenceEngineError):
            self.engine.assess("v1", reviewer="", reviewed_at="now",
                               relevance="RELEVANT", scope="scope", limitations="")

    def test_assessment_preserves_conflicts_without_claim_promotion(self):
        self.engine.capture(self.snapshot("v1"))
        self.engine.capture(self.snapshot("v2", b"counter-source"))
        result = self.engine.assess("v1", reviewer="reviewer-label", reviewed_at="2026-12-19",
            relevance="PARTIALLY_RELEVANT", scope="limited population",
            limitations="small sample", conflicting_evidence_ids=["v2"])
        self.assertEqual(result["conflicting_evidence_ids"], ["v2"])
        self.assertEqual(result["epistemic_status"], "NOT_ASSESSED")

    def test_no_network_or_file_retrieval_api(self):
        self.assertFalse(hasattr(self.engine, "fetch"))
        self.assertFalse(hasattr(self.engine, "read_file"))

if __name__ == "__main__":
    unittest.main()
