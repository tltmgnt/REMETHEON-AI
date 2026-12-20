import tempfile
import unittest
from pathlib import Path
from remetheon.research.evidence_engine import EvidenceSnapshot
from remetheon.research.evidence_registry import EvidenceRegistryError, PersistentEvidenceRegistry
from remetheon.research.research_store import PersistentResearchStore

class PersistentEvidenceRegistryTests(unittest.TestCase):
    def test_capture_retrieve_compare_and_persist(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "store.json"
            registry = PersistentEvidenceRegistry(store_path=path)
            registry.capture(EvidenceSnapshot("v1", "https://example.org/paper", "text/plain", b"original", "t1"))
            registry.capture(EvidenceSnapshot("v2", "https://example.org/paper", "text/plain", b"revised", "t2"))
            self.assertEqual(registry.get("v1").content, b"original")
            self.assertFalse(registry.compare("v1", "v2")["same_content"])
            restored = PersistentEvidenceRegistry(store_path=path)
            self.assertEqual(restored.get("v2").content, b"revised")

    def test_links_version_to_hypothesis_lineage(self):
        store = PersistentResearchStore()
        store.graph.add_node("hyp-1", "hypothesis", {"content": "candidate"}, ["unverified"])
        registry = PersistentEvidenceRegistry(store=store)
        registry.capture(EvidenceSnapshot("ev-1", "https://example.org", "text/plain", b"evidence", "t"), ["hyp-1"])
        lineage = registry.lineage("ev-1")
        self.assertEqual(lineage[0]["node"]["id"], "hyp-1")
        self.assertEqual(lineage[0]["edge"]["kind"], "references")

    def test_assessment_preserves_conflicts_without_acceptance(self):
        registry = PersistentEvidenceRegistry()
        for evidence_id, content in (("ev-a", b"A"), ("ev-b", b"B")):
            registry.capture(EvidenceSnapshot(evidence_id, "https://example.org", "text/plain", content, "t"))
        result = registry.assess("ev-a", reviewer="reviewer", reviewed_at="t",
            relevance="PARTIALLY_RELEVANT", scope="limited", limitations="small sample",
            conflicting_evidence_ids=["ev-b"])
        self.assertEqual(result["conflicting_evidence_ids"], ["ev-b"])
        self.assertEqual(result["epistemic_status"], "NOT_ASSESSED")

    def test_duplicate_or_unknown_version_fails_closed(self):
        registry = PersistentEvidenceRegistry()
        with self.assertRaises(EvidenceRegistryError):
            registry.get("missing")
        snapshot = EvidenceSnapshot("ev", "https://example.org", "text/plain", b"x", "t")
        registry.capture(snapshot)
        with self.assertRaises(EvidenceRegistryError):
            registry.capture(snapshot)

    def test_lineage_requires_existing_research_artifact(self):
        registry = PersistentEvidenceRegistry()
        with self.assertRaises(EvidenceRegistryError):
            registry.capture(EvidenceSnapshot("ev", "https://example.org", "text/plain", b"x", "t"), ["missing"])

if __name__ == "__main__":
    unittest.main()
