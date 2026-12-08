import copy
import json
import sqlite3
import unittest

from mathos.research.topos_adapter import create_packet
from mathos.research.topos_workflow import STAGES, advance, start_run
from mathos.research.topos_persistence import ToposWorkflowStore


def completed_run():
    packet = create_packet(claim="A implies A", domain="logic")
    run = start_run(packet)
    artifacts = [
        {"normalized_claim": "A implies A", "scope": "propositional logic", "key_terms": [],
         "assumptions": [], "operational_test": "construct identity proof"},
        {"hypotheses": [{"name": "identity", "explanation": "reflexivity",
                         "predictions": ["always holds"],
                         "discriminating_observations": ["truth table"]}],
         "missing_alternatives": []},
        {"evidence": [], "evidence_gaps": [], "assessment": "no external evidence required"},
        {"potential_counterexamples": [], "failure_modes": [],
         "strongest_challenge": "none identified", "tests_that_could_disconfirm": []},
        {"unsupported_conclusions": [], "hidden_assumptions": [],
         "reasoning_gaps": [], "confidence_calibration": "reasonable",
         "audit_summary": "scope is explicit"},
        {"status": "supported", "confidence": "high", "rationale": "identity",
         "decisive_evidence": [], "unresolved_questions": [], "abstention_reason": None},
    ]
    for stage, artifact in zip(STAGES, artifacts):
        run = advance(run, stage, artifact)
    return run


class ToposWorkflowPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.store = ToposWorkflowStore(self.db)

    def tearDown(self):
        self.db.close()

    def test_save_load_round_trip_and_resume(self):
        run = completed_run()
        saved = self.store.save(run)
        loaded = self.store.load(run["workflow_id"])
        self.assertEqual(loaded, run)
        self.assertEqual(saved["event_count"], 6)
        self.assertEqual(saved["assurance"], "agent_analysis_only")

    def test_monotonic_progress_and_rewrite_rejected(self):
        packet = create_packet(claim="A implies A", domain="logic")
        run = start_run(packet)
        self.store.save(run)
        advanced = advance(run, STAGES[0], {
            "normalized_claim": "A implies A", "scope": "logic", "key_terms": [],
            "assumptions": [], "operational_test": "identity",
        })
        self.store.save(advanced)
        with self.assertRaises(ValueError):
            self.store.save(run)

    def test_snapshot_tamper_detected(self):
        run = completed_run()
        self.store.save(run)
        self.db.execute(
            "UPDATE topos_research_workflow SET snapshot=? WHERE workflow_id=?",
            (json.dumps({"broken": True}), run["workflow_id"]),
        )
        with self.assertRaises(ValueError):
            self.store.load(run["workflow_id"])

    def test_missing_workflow(self):
        with self.assertRaises(KeyError):
            self.store.load("missing")


if __name__ == "__main__":
    unittest.main()
