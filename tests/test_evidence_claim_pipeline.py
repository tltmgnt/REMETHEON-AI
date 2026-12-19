"""Tests for evidence-to-candidate review-package construction."""
import unittest

from remetheon.research.evidence_engine import EvidenceSnapshot
from remetheon.research.evidence_registry import PersistentEvidenceRegistry
from remetheon.research.evidence_claim_pipeline import EvidenceClaimPipeline, EvidenceClaimPipelineError
from remetheon.research.research_store import PersistentResearchStore


class EvidenceClaimPipelineTests(unittest.TestCase):
    def setUp(self):
        self.store = PersistentResearchStore()
        self.store.graph.add_node("hyp-1", "hypothesis", {
            "content": "Candidate statement", "evidence_refs": ["ev-1", "ev-missing"]
        }, ["unverified"])
        self.registry = PersistentEvidenceRegistry(store=self.store)
        self.registry.capture(EvidenceSnapshot("ev-1", "https://example.org/a",
            "text/plain", b"source A", "t"), ["hyp-1"])
        self.pipeline = EvidenceClaimPipeline(self.registry)

    def test_missing_reference_is_incomplete_and_traceable(self):
        package = self.pipeline.build_review_package("hyp-1")
        self.assertEqual(package["status"], "INCOMPLETE_EVIDENCE")
        self.assertEqual(package["missing_evidence_refs"], ["ev-missing"])
        self.assertEqual(package["resolved_evidence"][0]["capture_event_sequences"], [0])
        self.assertFalse(package["governance"]["claim_state_mutated"])

    def test_conflicting_assessment_is_preserved(self):
        self.registry.capture(EvidenceSnapshot("ev-2", "https://example.org/b",
            "text/plain", b"source B", "t"))
        self.registry.assess("ev-1", reviewer="r", reviewed_at="t", relevance="RELEVANT",
            scope="scope", limitations="limits", conflicting_evidence_ids=["ev-2"])
        package = self.pipeline.build_review_package("hyp-1")
        self.assertEqual(package["status"], "INCOMPLETE_EVIDENCE")
        self.assertEqual(package["conflicts"][0]["conflicting_evidence_ids"], ["ev-2"])

    def test_fully_resolved_but_unassessed(self):
        self.store.graph.nodes["hyp-1"]["payload"]["evidence_refs"] = ["ev-1"]
        package = self.pipeline.build_review_package("hyp-1")
        self.assertEqual(package["status"], "UNASSESSED_EVIDENCE")

    def test_assessed_without_conflict_ready_for_human_review_only(self):
        self.store.graph.nodes["hyp-1"]["payload"]["evidence_refs"] = ["ev-1"]
        self.registry.assess("ev-1", reviewer="r", reviewed_at="t", relevance="RELEVANT",
            scope="scope", limitations="limits")
        package = self.pipeline.build_review_package("hyp-1")
        self.assertEqual(package["status"], "READY_FOR_HUMAN_REVIEW")
        self.assertFalse(package["governance"]["tectx_transition_requested"])
        self.assertEqual(package["candidate"]["epistemic_disposition"], "UNVERIFIED_CANDIDATE")


    def test_conflicting_status_when_all_references_resolve(self):
        self.store.graph.nodes["hyp-1"]["payload"]["evidence_refs"] = ["ev-1"]
        self.registry.capture(EvidenceSnapshot("ev-2", "https://example.org/b",
            "text/plain", b"source B", "t"))
        self.registry.assess("ev-1", reviewer="r", reviewed_at="t", relevance="RELEVANT",
            scope="scope", limitations="limits", conflicting_evidence_ids=["ev-2"])
        package = self.pipeline.build_review_package("hyp-1")
        self.assertEqual(package["status"], "CONFLICTING_EVIDENCE")
        self.assertEqual(package["conflicts"][0]["conflicting_evidence_ids"], ["ev-2"])

    def test_no_evidence_and_unknown_candidate(self):
        self.store.graph.add_node("finding-0", "finding", {"content": "No refs"}, [])
        self.assertEqual(self.pipeline.build_review_package("finding-0")["status"], "NO_EVIDENCE")
        with self.assertRaises(EvidenceClaimPipelineError):
            self.pipeline.build_review_package("not-here")

    def test_inconsistent_graph_link_fails_closed(self):
        self.store.graph.edges.clear()
        with self.assertRaises(EvidenceClaimPipelineError):
            self.pipeline.build_review_package("hyp-1")


if __name__ == "__main__":
    unittest.main()
