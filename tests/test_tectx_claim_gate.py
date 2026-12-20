import unittest

from remetheon.research.tectx_claim_gate import evaluate_transition


def claim(state="UNDER_REVIEW", refs=None):
    return {"id": "c-1", "state": state, "evidence_refs": ["ev-1"] if refs is None else refs}


def review(decision="APPROVE", reviewer="reviewer-a"):
    return {
        "reviewer_id": reviewer,
        "reviewed_at": "2026-12-19T12:00:00Z",
        "scope": "claim c-1 and cited evidence",
        "rationale": "Reviewed supplied evidence against stated criteria",
        "decision": decision,
    }


class TectxClaimGateTests(unittest.TestCase):
    def test_supported_is_only_eligible_not_authorized(self):
        result = evaluate_transition(
            claim(), {"target_state": "SUPPORTED", "review": review()},
            known_evidence_ids={"ev-1"},
        )
        self.assertEqual(result["status"], "ELIGIBLE_FOR_EXTERNAL_GOVERNANCE")
        self.assertFalse(result["transition_authorized"])
        self.assertFalse(result["claim_mutated"])
        self.assertFalse(result["identity_authenticated"])

    def test_missing_or_broken_evidence_blocks_support(self):
        no_refs = evaluate_transition(
            claim(refs=[]), {"target_state": "SUPPORTED", "review": review()},
            known_evidence_ids={"ev-1"},
        )
        broken = evaluate_transition(
            claim(refs=["missing"]), {"target_state": "SUPPORTED", "review": review()},
            known_evidence_ids={"ev-1"},
        )
        self.assertEqual(no_refs["status"], "BLOCKED")
        self.assertEqual(broken["status"], "BLOCKED")

    def test_wrong_decision_blocks_transition(self):
        result = evaluate_transition(
            claim(), {"target_state": "SUPPORTED", "review": review("REJECT")},
            known_evidence_ids={"ev-1"},
        )
        self.assertEqual(result["status"], "BLOCKED")

    def test_reproduced_requires_prior_support_and_independent_reviewer(self):
        request = {
            "target_state": "REPRODUCED",
            "review": review(reviewer="reviewer-a"),
            "reproduction": {
                "outcome": "REPRODUCED",
                "environment_digest": "sha256:abc",
                "independent_reviewer_id": "reviewer-a",
            },
        }
        result = evaluate_transition(
            claim(state="SUPPORTED"), request, known_evidence_ids={"ev-1"}
        )
        self.assertEqual(result["status"], "BLOCKED")
        request["reproduction"]["independent_reviewer_id"] = "reviewer-b"
        result = evaluate_transition(
            claim(state="SUPPORTED"), request, known_evidence_ids={"ev-1"}
        )
        self.assertEqual(result["status"], "ELIGIBLE_FOR_EXTERNAL_GOVERNANCE")

    def test_rejected_claim_cannot_be_reopened(self):
        result = evaluate_transition(
            claim(state="REJECTED"), {"target_state": "UNDER_REVIEW"},
            known_evidence_ids={"ev-1"},
        )
        self.assertEqual(result["status"], "BLOCKED")

    def test_proposed_requires_review_record_to_enter_review(self):
        result = evaluate_transition(
            claim(state="PROPOSED"), {"target_state": "UNDER_REVIEW"},
            known_evidence_ids={"ev-1"},
        )
        self.assertEqual(result["status"], "REVIEW_REQUIRED")


if __name__ == "__main__":
    unittest.main()
