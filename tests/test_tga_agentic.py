import unittest

from remetheon.research.tga_agentic import (
    SCHEMA, TGAAgentOrchestrator, validate_input, canonical_digest,
)


def fixture():
    return {
        "schema": SCHEMA,
        "observed": {
            "nodes": ["A", "B"], "edges": [["A", "B"]],
            "transitions": ["steady"], "constraints": ["mass_balance"],
            "evidence_requirements": ["measurement_1"],
        },
        "target": {
            "nodes": ["A", "B", "C"], "edges": [["A", "B"], ["B", "C"]],
            "transitions": ["steady", "phase_change"],
            "constraints": ["mass_balance", "energy_balance"],
            "evidence_requirements": ["measurement_1", "replication"],
        },
        "assumptions": [{"id": "ideal_mix", "validated": False}],
        "evidence": [{"id": "ev-1", "source": "synthetic-fixture"}],
        "claims": [
            {"id": "claim-1", "state": "SUPPORTED", "evidence_refs": ["ev-1"]},
            {"id": "claim-2", "state": "PROPOSED", "evidence_refs": ["missing"]},
        ],
    }


class TGAAgenticTests(unittest.TestCase):
    def test_detects_all_five_gap_classes(self):
        report = TGAAgentOrchestrator().run(fixture())
        kinds = {item["type"] for item in report["gap_findings"]}
        self.assertEqual(kinds, {"structural", "connectivity", "dynamic", "causal_constraint", "evidence"})

    def test_limitation_and_nonclaim_agents_are_fail_closed(self):
        report = TGAAgentOrchestrator().run(fixture())
        self.assertTrue(any(x["class"] == "UNVERIFIED_ASSUMPTION" for x in report["limitation_findings"]))
        dispositions = {x["claim_id"]: x["disposition"] for x in report["nonclaim_findings"]}
        self.assertEqual(dispositions["claim-1"], "REVIEW_REQUIRED")
        self.assertEqual(dispositions["claim-2"], "BLOCK_BROKEN_REFERENCES")
        self.assertFalse(report["governance"]["automatic_claim_promotion"])

    def test_dangling_edges_rejected(self):
        data = fixture()
        data["observed"]["edges"].append(["A", "missing"])
        with self.assertRaisesRegex(ValueError, "unknown nodes"):
            validate_input(data)

    def test_duplicate_evidence_ids_rejected(self):
        data = fixture()
        data["evidence"].append({"id": "ev-1"})
        with self.assertRaisesRegex(ValueError, "unique"):
            validate_input(data)

    def test_report_digest_is_deterministic(self):
        first = TGAAgentOrchestrator().run(fixture())
        second = TGAAgentOrchestrator().run(fixture())
        self.assertEqual(first["report_digest"], second["report_digest"])
        self.assertEqual(canonical_digest({"b": 2, "a": 1}), canonical_digest({"a": 1, "b": 2}))

    def test_no_evidence_does_not_mean_claim_is_false(self):
        data = fixture()
        data["evidence"] = []
        data["claims"] = [{"id": "c", "state": "PROPOSED", "evidence_refs": []}]
        report = TGAAgentOrchestrator().run(data)
        self.assertEqual(report["nonclaim_findings"][0]["disposition"], "BLOCK_UNSUPPORTED_ACCEPTANCE")
        self.assertEqual(report["nonclaim_findings"][0]["input_state"], "PROPOSED")


if __name__ == "__main__":
    unittest.main()
