import unittest

from mathos.research.topos_adapter import ingest_topos_report
from mathos.research.unified_research import UnifiedResearch
from mathos.research import domain_router


REPORT = {
    "claim": "There are four primes below ten.",
    "domain": "number_theory",
    "formalization": {
        "normalized_claim": "For n=10, the count of primes below n is four.",
        "scope": "Finite input n=10.",
        "key_terms": ["prime", "count"],
        "assumptions": ["The bound is ten."],
        "operational_test": "Replay prime.count with n=10.",
    },
    "hypotheses": {
        "hypotheses": [{
            "name": "H1", "explanation": "The count is four.",
            "predictions": ["The native replay reports four."],
            "discriminating_observations": ["Independent replay agrees."],
        }],
        "missing_alternatives": [],
    },
    "evidence_assessment": {
        "evidence": [{
            "statement": "A bounded computation reports four.",
            "source": "fixture://prime-count/10",
            "source_type": "local_test",
            "supports": ["H1"], "challenges": [],
            "reliability": "unknown", "caveats": ["Finite case only."],
        }],
        "evidence_gaps": ["No universal statement is established."],
        "assessment": "Finite evidence only.",
    },
    "falsification": {
        "potential_counterexamples": [],
        "failure_modes": ["Input encoding error."],
        "strongest_challenge": "The claim only concerns n=10.",
        "tests_that_could_disconfirm": ["Replay independently."],
    },
    "independent_audit": {
        "unsupported_conclusions": ["No general theorem follows."],
        "hidden_assumptions": ["Input is encoded correctly."],
        "reasoning_gaps": [],
        "confidence_calibration": "reasonable",
        "audit_summary": "Scope is appropriately bounded.",
    },
    "verdict": {
        "status": "inconclusive", "confidence": "moderate",
        "rationale": "The finite result does not establish a universal theorem.",
        "decisive_evidence": ["Finite replay."],
        "unresolved_questions": ["Can this be generalized?"],
        "abstention_reason": None,
    },
}


class ToposReportBridgeTests(unittest.TestCase):
    def test_report_becomes_completed_six_stage_workflow(self):
        result = ingest_topos_report(REPORT)
        self.assertEqual(result["workflow"]["status"], "complete")
        self.assertEqual(result["disposition"]["verdict"]["status"], "inconclusive")
        self.assertEqual(result["disposition"]["assurance"], "agent_analysis_only")
        self.assertEqual(result["packet"]["evidence"][0]["provenance"], "unverified")
        self.assertTrue(result["disposition"]["native_verification_required"])

    def test_explicit_target_routes_to_native_queue(self):
        queue = UnifiedResearch(":memory:")
        try:
            target = domain_router.request("prime.count", {"n": 10})
            result = ingest_topos_report(REPORT, queue=queue, verification_target=target)
            self.assertEqual(result["verification"]["assurance"], "pending_native_replay")
            rid = result["verification"]["verification_job"]["id"]
            self.assertEqual(queue.domain_status(rid)["status"], "queued")
        finally:
            queue.close()

    def test_never_infers_verification_target_from_claim(self):
        queue = UnifiedResearch(":memory:")
        try:
            with self.assertRaises(ValueError):
                ingest_topos_report(REPORT, queue=queue)
        finally:
            queue.close()


if __name__ == "__main__":
    unittest.main()
