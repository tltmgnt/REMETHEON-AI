import unittest
from hashlib import sha256
import json
from remetheon.research.authenticated_governance import AuthenticatedGovernanceError, AuthenticatedGovernanceService
from remetheon.research.governance_workflow import HumanGovernanceWorkflow
from remetheon.research.research_store import PersistentResearchStore

class AuthenticatedGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.store = PersistentResearchStore()
        self.store.graph.add_node("hyp-1", "hypothesis", {"content": "candidate"}, [])
        package = {"schema":"remetheon.evidence-claim-review/1","status":"READY_FOR_HUMAN_REVIEW",
                   "candidate":{"node_id":"hyp-1","kind":"hypothesis"},
                   "requested_evidence_refs":["ev-1"],"resolved_evidence":[{"evidence_id":"ev-1"}]}
        raw=json.dumps(package,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
        package["package_digest"]=sha256(raw).hexdigest()
        self.package=package
        self.principals={
            "reviewer":self.p("alice",["research_reviewer"]),
            "approver":self.p("bob",["governance_approver"]),
            "same":self.p("alice",["governance_approver"]),
            "wrong":self.p("mallory",["viewer"]),
            "expired":dict(self.p("eve",["research_reviewer"]),expires_at="2020-01-01T00:00:00Z"),
            "untrusted":dict(self.p("bob",["governance_approver"]),issuer="https://evil.example")}
        def verify(value):
            if value=="bad": raise ValueError("bad assertion")
            return self.principals[value]
        self.service=AuthenticatedGovernanceService(HumanGovernanceWorkflow(self.store,["alice","bob"]),
            verifier=verify,trusted_issuers={"https://id.example"})
    @staticmethod
    def p(subject,roles):
        return {"issuer":"https://id.example","subject":subject,"roles":roles,
                "issued_at":"2026-12-19T12:00:00Z","expires_at":"2026-12-19T13:00:00Z",
                "assertion_digest":"a"*64}
    def call(self, reviewer="reviewer", approver="approver"):
        return self.service.authorize_dual_control(self.package,current_state="UNDER_REVIEW",
            target_state="SUPPORTED",reviewer_assertion=reviewer,approver_assertion=approver,
            reviewed_at="2026-12-19T12:30:00Z",scope="claim and evidence",
            rationale="independent review",decision="APPROVE")
    def test_dual_control_records_two_decisions_without_transition(self):
        result=self.call()
        self.assertEqual(result["status"],"DUAL_CONTROL_RECORDED")
        self.assertTrue(result["identity_authenticated"])
        self.assertFalse(result["transition_applied"])
        self.assertEqual(len(self.store.ledger.events),2)
    def test_same_subject_rejected(self):
        with self.assertRaises(AuthenticatedGovernanceError): self.call("reviewer","same")
        self.assertEqual(len(self.store.ledger.events),0)
    def test_missing_role_rejected(self):
        with self.assertRaises(AuthenticatedGovernanceError): self.call("wrong","approver")
        self.assertEqual(len(self.store.ledger.events),0)
    def test_untrusted_issuer_rejected(self):
        with self.assertRaises(AuthenticatedGovernanceError): self.call("reviewer","untrusted")
        self.assertEqual(len(self.store.ledger.events),0)
    def test_expired_assertion_rejected(self):
        with self.assertRaises(AuthenticatedGovernanceError): self.call("expired","approver")
        self.assertEqual(len(self.store.ledger.events),0)
    def test_verifier_failure_rejected(self):
        with self.assertRaises(AuthenticatedGovernanceError): self.call("bad","approver")
        self.assertEqual(len(self.store.ledger.events),0)

if __name__=="__main__": unittest.main()
