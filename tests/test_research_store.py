import json
import tempfile
import unittest
from pathlib import Path

from remetheon.research.research_store import (
    EvidenceProvenanceLedger, PersistentResearchStore, ResearchStoreError,
)


class ResearchStoreTests(unittest.TestCase):
    def test_persistent_round_trip(self):
        store = PersistentResearchStore()
        store.graph.add_node("run-1", "research_run", {"status": "COMPLETED"})
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "store.json"
            store.save(path)
            loaded = PersistentResearchStore.load(path)
        self.assertEqual(loaded.to_dict(), store.to_dict())

    def test_capture_is_unreviewed_and_not_epistemically_accepted(self):
        ledger = EvidenceProvenanceLedger()
        ledger.capture("ev-1", source_uri="https://example.org/paper",
                       captured_at="2026-12-19T12:00:00Z",
                       source_digest="sha256:abc")
        record = ledger.events[0]["record"]
        self.assertEqual(record["integrity_status"], "UNREVIEWED")
        self.assertEqual(record["epistemic_status"], "NOT_ASSESSED")

    def test_integrity_review_appends_without_claim_promotion(self):
        ledger = EvidenceProvenanceLedger()
        ledger.capture("ev-1", source_uri="https://example.org",
                       captured_at="2026-12-19T12:00:00Z", source_digest="sha256:abc")
        event = ledger.review_integrity("ev-1", decision="MATCH",
                                        reviewed_at="2026-12-19T12:10:00Z",
                                        reviewer="reviewer-1",
                                        observed_digest="sha256:abc")
        self.assertEqual(event["record"]["decision"], "MATCH")
        self.assertEqual(event["record"]["epistemic_status"], "NOT_ASSESSED")
        self.assertEqual(len(ledger.events), 2)

    def test_rejects_duplicate_capture_and_review_without_capture(self):
        ledger = EvidenceProvenanceLedger()
        with self.assertRaises(ResearchStoreError):
            ledger.review_integrity("missing", decision="MATCH",
                                    reviewed_at="t", reviewer="r", observed_digest="d")
        args = dict(source_uri="https://example.org", captured_at="t",
                    source_digest="sha256:x")
        ledger.capture("ev", **args)
        with self.assertRaises(ResearchStoreError):
            ledger.capture("ev", **args)

    def test_ledger_and_store_tampering_are_rejected(self):
        ledger = EvidenceProvenanceLedger()
        ledger.capture("ev", source_uri="https://example.org", captured_at="t",
                       source_digest="sha256:x")
        snapshot = ledger.to_dict()
        snapshot["events"][0]["record"]["source_uri"] = "https://evil.example"
        with self.assertRaises(ResearchStoreError):
            EvidenceProvenanceLedger.from_dict(snapshot)
        store = PersistentResearchStore(ledger=ledger).to_dict()
        store["evidence_ledger"]["events"][0]["record"]["source_uri"] = "tampered"
        with self.assertRaises(ResearchStoreError):
            PersistentResearchStore.from_dict(store)

    def test_event_chain_rejects_reordered_or_modified_history(self):
        ledger = EvidenceProvenanceLedger()
        ledger.capture("ev", source_uri="https://example.org", captured_at="t",
                       source_digest="sha256:x")
        events = list(reversed(ledger.events))
        with self.assertRaises(ResearchStoreError):
            EvidenceProvenanceLedger(events)


if __name__ == "__main__":
    unittest.main()
