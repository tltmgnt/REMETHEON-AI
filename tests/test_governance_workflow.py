"""Human governance workflow tests."""
import unittest

from remetheon.research.evidence_engine import EvidenceSnapshot
from remetheon.research.evidence_registry import PersistentEvidenceRegistry
from remetheon.research.evidence_claim_pipeline import EvidenceClaimPipeline
from remetheon.research.governance_workflow import HumanGovernanceWorkflow, GovernanceWorkflowError
from remetheon.research.research_store import PersistentResearchStore


class HumanGovernanceWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.store = PersistentResearchStore()
        self.store.graph.add_node("hyp-1", "hypothesis", {
            "content": "Candidate", "evidence_refs": ["ev-1"]
        }, ["unverified"])
        registry = PersistentEvidenceRegistry(store=self.store)
        registry.capture(EvidenceSnapshot("ev-1", "https://example.org",
            "text/plain", b"evidence", "t"), ["hyp-1"])
        registry.assess("ev-1", reviewer="evidence-reviewer", reviewed_at="t",
            relevance="RELEVANT", scope="scope", limitations="limits")
        self.package = EvidenceClaimPipeline(registry).build_review_package("hyp-1")
        self.workflow = HumanGovernanceWorkflow(self.store, ["reviewer-a"])

    def decide(self, reviewer="reviewer-a"):
        return self.workflow.record_decision(
            self.package, current_state="UNDER_REVIEW", target_state="SUPPORTED",
            reviewer_id=reviewer, reviewed_at="t", scope="candidate and evidence",
            rationale="Explicit human approval after review", decision="APPROVE")

    def test_authorized_reviewer_creates_auditable_decision_not_transition(self):
        result = self.decide()
        self.assertEqual(result["status"], "AUTHORIZED_FOR_EXTERNAL_APPLY")
        self.assertFalse(result["identity_authenticated"])
        self.assertFalse(result["transition_applied"])
        event = self.store.ledger.events[-1]
        self.assertEqual(event["event_type"], "CLAIM_GOVERNANCE_DECIDED")
        self.assertEqual(event["record"]["package_digest"], self.package["package_digest"])

    def test_unauthorized_reviewer_is_recorded_as_denied(self):
        result = self.decide("unknown-reviewer")
        self.assertEqual(result["status"], "DENIED_UNAUTHORIZED_REVIEWER")
        self.assertFalse(result["transition_applied"])
        self.assertEqual(self.store.ledger.events[-1]["record"]["policy_status"],
                         "DENIED_UNAUTHORIZED_REVIEWER")

    def test_incomplete_or_conflicting_package_blocked(self):
        bad = dict(self.package)
        bad["status"] = "CONFLICTING_EVIDENCE"
        with self.assertRaises(GovernanceWorkflowError):
            self.workflow.record_decision(bad, current_state="UNDER_REVIEW",
                target_state="SUPPORTED", reviewer_id="reviewer-a", reviewed_at="t",
                scope="scope", rationale="rationale", decision="APPROVE")

    def test_tampered_package_rejected(self):
        bad = dict(self.package)
        bad["candidate"] = dict(bad["candidate"], content="tampered")
        with self.assertRaises(GovernanceWorkflowError):
            self.workflow.record_decision(bad, current_state="UNDER_REVIEW",
                target_state="SUPPORTED", reviewer_id="reviewer-a", reviewed_at="t",
                scope="scope", rationale="rationale", decision="APPROVE")

    def test_wrong_decision_or_transition_is_blocked(self):
        result = self.workflow.record_decision(self.package, current_state="UNDER_REVIEW",
            target_state="SUPPORTED", reviewer_id="reviewer-a", reviewed_at="t",
            scope="scope", rationale="rationale", decision="REJECT")
        self.assertEqual(result["status"], "BLOCKED_BY_TECTX_POLICY")

    def test_duplicate_authorized_reviewer_configuration_rejected(self):
        with self.assertRaises(GovernanceWorkflowError):
            HumanGovernanceWorkflow(self.store, ["reviewer-a", "reviewer-a"])


if __name__ == "__main__":
    unittest.main()
