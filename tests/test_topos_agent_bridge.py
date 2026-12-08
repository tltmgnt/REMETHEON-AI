import sqlite3
import unittest

from mathos.research.topos_agent_bridge import ingest_and_persist
from mathos.research.topos_persistence import ToposWorkflowStore


class Memory:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")


def report():
    return {
        "claim": "A implies A",
        "domain": "logic",
        "formalization": {
            "normalized_claim": "A implies A", "scope": "propositional logic",
            "key_terms": ["A"], "assumptions": [],
            "operational_test": "construct identity proof",
        },
        "hypotheses": {
            "hypotheses": [{
                "name": "identity", "explanation": "reflexivity",
                "predictions": ["always holds"],
                "discriminating_observations": ["truth table"],
            }],
            "missing_alternatives": [],
        },
        "evidence_assessment": {
            "evidence": [{
                "statement": "A is equivalent to A", "source": None,
                "source_type": "logical definition", "supports": ["claim"],
                "challenges": [], "reliability": "unknown", "caveats": [],
            }],
            "evidence_gaps": [], "assessment": "formal identity",
        },
        "falsification": {
            "potential_counterexamples": [], "failure_modes": [],
            "strongest_challenge": "none identified",
            "tests_that_could_disconfirm": [],
        },
        "independent_audit": {
            "unsupported_conclusions": [], "hidden_assumptions": [],
            "reasoning_gaps": [], "confidence_calibration": "reasonable",
            "audit_summary": "scope is explicit",
        },
        "verdict": {
            "status": "supported", "confidence": "high",
            "rationale": "identity", "decisive_evidence": [],
            "unresolved_questions": [], "abstention_reason": None,
        },
    }


class ToposAgentBridgeTests(unittest.TestCase):
    def test_report_imports_and_persists_in_existing_memory(self):
        memory = Memory()
        try:
            result = ingest_and_persist(report(), memory=memory)
            self.assertEqual(result["assurance"], "agent_analysis_only")
            self.assertEqual(result["persistence"]["event_count"], 6)
            loaded = ToposWorkflowStore(memory.db).load(
                result["workflow"]["workflow_id"])
            self.assertEqual(loaded, result["workflow"])
            self.assertEqual(
                loaded["artifacts"]["falsifier"]["potential_counterexamples"], [])
        finally:
            memory.db.close()

    def test_requires_explicit_queue_target_pair(self):
        memory = Memory()
        try:
            with self.assertRaises(ValueError):
                ingest_and_persist(report(), memory=memory, queue=object())
        finally:
            memory.db.close()


if __name__ == "__main__":
    unittest.main()
