import unittest

from remetheon.research.research_memory import (
    MemoryGraphError, ResearchMemoryGraph, ingest_orchestration_report,
)


class ResearchMemoryGraphTests(unittest.TestCase):
    def test_round_trip_preserves_graph_and_digest(self):
        graph = ResearchMemoryGraph()
        graph.add_node("run-1", "research_run", {"status": "COMPLETED"})
        graph.add_node("hyp-1", "hypothesis", {"text": "Candidate"})
        graph.add_edge("edge-1", "contains", "run-1", "hyp-1")
        restored = ResearchMemoryGraph.from_dict(graph.to_dict())
        self.assertEqual(restored.to_dict(), graph.to_dict())

    def test_tampered_snapshot_is_rejected(self):
        graph = ResearchMemoryGraph()
        graph.add_node("run-1", "research_run", {"status": "COMPLETED"})
        snapshot = graph.to_dict()
        snapshot["nodes"][0]["payload"]["status"] = "SUPPORTED"
        with self.assertRaises(MemoryGraphError):
            ResearchMemoryGraph.from_dict(snapshot)

    def test_rejects_missing_edge_endpoint_and_duplicate_node(self):
        graph = ResearchMemoryGraph()
        graph.add_node("run-1", "research_run", {})
        with self.assertRaises(MemoryGraphError):
            graph.add_node("run-1", "research_run", {})
        with self.assertRaises(MemoryGraphError):
            graph.add_edge("e1", "contains", "run-1", "missing")

    def test_query_and_neighbors(self):
        graph = ResearchMemoryGraph()
        graph.add_node("a", "research_run", {}, ["unverified"])
        graph.add_node("b", "finding", {})
        graph.add_edge("e", "contains", "a", "b")
        self.assertEqual(len(graph.query_nodes(label="unverified")), 1)
        self.assertEqual(graph.neighbors("a", "out")[0]["node"]["id"], "b")

    def test_ingest_preserves_candidate_and_unresolved_evidence_status(self):
        graph = ResearchMemoryGraph()
        report = {
            "status": "COMPLETED",
            "governance": {"transition_authorized": False},
            "runtime": {"results": [{
                "agent_id": "hypothesis_generation",
                "output": {"artifacts": [{
                    "kind": "hypothesis", "content": "Candidate H",
                    "evidence_refs": ["E-1"]
                }]}
            }]}
        }
        run_id = ingest_orchestration_report(graph, report, {"question": "Q"})
        self.assertEqual(graph.nodes[run_id]["payload"]["epistemic_disposition"],
                         "UNVERIFIED_RESEARCH_OUTPUT")
        self.assertEqual(len(graph.query_nodes(kind="hypothesis")), 1)
        refs = graph.query_nodes(kind="evidence_reference")
        self.assertEqual(refs[0]["payload"]["resolution"], "UNRESOLVED")

    def test_ingest_same_report_is_idempotent_for_run_node(self):
        graph = ResearchMemoryGraph()
        report = {"status": "COMPLETED", "runtime": {"results": []}}
        first = ingest_orchestration_report(graph, report, {"question": "Q"})
        second = ingest_orchestration_report(graph, report, {"question": "Q"})
        self.assertEqual(first, second)
        self.assertEqual(len(graph.query_nodes(kind="research_run")), 1)


if __name__ == "__main__":
    unittest.main()
