import copy
import unittest

from mathos.research.topos_adapter import create_packet
from mathos.research.topos_workflow import (
    STAGES, advance, disposition, stage_input, start_run,
)


FORMAL = {"normalized_claim": "For this finite input, the count is four.",
          "scope": "n=10", "key_terms": ["prime"], "assumptions": ["n is ten"],
          "operational_test": "Replay prime.count(n=10)."}
HYPOTHESES = {"hypotheses": [{"name": "H1", "explanation": "The count is four.",
    "predictions": ["The certificate reports four."],
    "discriminating_observations": ["Independent replay agrees."]}],
    "missing_alternatives": []}
EVIDENCE = {"evidence": [{"statement": "A local computation reports four.",
    "source": "fixture://prime-count/10", "source_type": "local_test",
    "supports": ["H1"], "challenges": [], "reliability": "unknown", "caveats": ["Finite case only."]}],
    "evidence_gaps": ["No universal result follows."], "assessment": "Limited finite evidence."}
FALSIFIER = {"potential_counterexamples": [], "failure_modes": ["Input encoding error."],
    "strongest_challenge": "The result only covers n=10.",
    "tests_that_could_disconfirm": ["Replay with a second implementation."]}
AUDIT = {"unsupported_conclusions": ["No universal claim is established."],
    "hidden_assumptions": ["The input is correctly encoded."], "reasoning_gaps": [],
    "confidence_calibration": "reasonable", "audit_summary": "Scope is appropriately limited."}
REFEREE = {"status": "inconclusive", "confidence": "moderate",
    "rationale": "The finite result does not establish a broader proposition.",
    "decisive_evidence": ["Finite replay only."],
    "unresolved_questions": ["Can the result be generalized?"],
    "abstention_reason": None}
OUTPUTS = [FORMAL, HYPOTHESES, EVIDENCE, FALSIFIER, AUDIT, REFEREE]


def packet():
    return create_packet(claim="There are four primes below ten.",
        domain="number_theory", assumptions=["Finite bound ten."],
        hypotheses=["The count is four."],
        evidence=[{"locator": "fixture://prime-count/10",
            "description": "Local result", "provenance": "unverified", "sha256": None}],
        proof_obligations=["Replay exact finite operation."])


class ToposWorkflowTests(unittest.TestCase):
    def test_six_stage_sequence_and_disposition(self):
        run = start_run(packet())
        for stage, output in zip(STAGES, OUTPUTS):
            self.assertEqual(stage_input(run)["stage"], stage)
            run = advance(run, stage, output)
        self.assertEqual(run["status"], "complete")
        result = disposition(run)
        self.assertEqual(result["research_disposition"], "inconclusive")
        self.assertEqual(result["assurance"], "agent_analysis_only")
        self.assertTrue(result["native_verification_required"])

    def test_out_of_order_stage_is_rejected(self):
        run = start_run(packet())
        with self.assertRaises(ValueError):
            advance(run, "referee", REFEREE)

    def test_auditor_input_precedes_verdict(self):
        run = start_run(packet())
        for stage, output in zip(STAGES[:4], OUTPUTS[:4]):
            run = advance(run, stage, output)
        view = stage_input(run)
        self.assertEqual(view["stage"], "auditor")
        self.assertEqual(view["context"]["audit_mode"],
                         "independent_review_before_referee")
        self.assertNotIn("referee", view["context"]["artifacts"])

    def test_tampered_transcript_is_rejected(self):
        run = start_run(packet())
        run = advance(run, STAGES[0], FORMAL)
        changed = copy.deepcopy(run)
        changed["artifacts"]["formalizer"]["scope"] = "unbounded"
        with self.assertRaises(ValueError):
            stage_input(changed)

    def test_invalid_role_output_is_rejected(self):
        run = start_run(packet())
        invalid = dict(FORMAL)
        invalid["verdict"] = "proved"
        with self.assertRaises(ValueError):
            advance(run, "formalizer", invalid)


if __name__ == "__main__":
    unittest.main()
