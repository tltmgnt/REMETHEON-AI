import tempfile
import unittest
from pathlib import Path

from remetheon.research.agent_runtime import RuntimePolicy
from remetheon.research.research_orchestrator import (
    ROLE_ORDER, ScientificResearchOrchestrator,
)
from remetheon.research.research_memory import ResearchMemoryGraph
from remetheon.research.research_store import PersistentResearchStore


def valid_output(agent_id, *, artifacts=None, status="COMPLETED"):
    return {
        "schema_version": "remetheon.agent-output/1",
        "agent_id": agent_id,
        "status": status,
        "summary": f"Output from {agent_id}",
        "artifacts": artifacts or [],
        "limitations": [],
        "requires_human_review": True,
    }


class ResearchOrchestratorTests(unittest.TestCase):
    def test_runs_seven_roles_in_order_and_preserves_outputs(self):
        calls = []
        def provider(*, agent_id, task, context):
            calls.append((agent_id, task["role"], task["instruction"], dict(context)))
            return valid_output(agent_id)
        report = ScientificResearchOrchestrator(provider).run({"question": "Study X"})
        self.assertEqual([item[0] for item in calls], list(ROLE_ORDER))
        self.assertEqual(report.status, "COMPLETED")
        self.assertEqual([r["agent_id"] for r in report.runtime["results"]], list(ROLE_ORDER))
        self.assertFalse(report.governance["transition_authorized"])

    def test_preserves_disagreement_artifacts_without_resolving_them(self):
        def provider(*, agent_id, task, context):
            artifacts = []
            if agent_id == "counterexample_red_team":
                artifacts = [{"kind": "counterclaim", "content": "Alternative explanation remains",
                              "evidence_refs": ["E-2"]}]
            return valid_output(agent_id, artifacts=artifacts)
        report = ScientificResearchOrchestrator(provider).run({"question": "Study X"})
        self.assertEqual(len(report.disagreement_register), 1)
        self.assertEqual(report.disagreement_register[0]["content"],
                         "Alternative explanation remains")

    def test_malformed_output_fails_closed(self):
        def provider(*, agent_id, task, context):
            return {"agent_id": agent_id}
        report = ScientificResearchOrchestrator(provider).run({"question": "Study X"})
        self.assertEqual(report.status, "FAILED")
        self.assertEqual(len(report.runtime["results"]), 0)

    def test_step_budget_can_stop_workflow(self):
        calls = []
        def provider(*, agent_id, task, context):
            calls.append(agent_id)
            return valid_output(agent_id)
        report = ScientificResearchOrchestrator(
            provider, RuntimePolicy(max_steps=2)
        ).run({"question": "Study X"})
        self.assertEqual(calls, list(ROLE_ORDER[:2]))
        self.assertEqual(report.status, "STEP_LIMIT_REACHED")

    def test_capability_requests_are_not_granted(self):
        def provider(**kwargs):
            raise AssertionError("provider must not be called")
        from remetheon.research.agent_runtime import AgentSpec, BoundedAgentRuntime
        runtime = BoundedAgentRuntime(
            [AgentSpec("research_discovery", "Research", ("execute_code",))],
            provider, RuntimePolicy(allowed_capabilities=())
        )
        report = runtime.run({})
        self.assertEqual(report.status, "BLOCKED")


    def test_each_run_is_ingested_into_scientific_memory(self):
        def provider(*, agent_id, task, context):
            return valid_output(agent_id, artifacts=(
                [{"kind": "hypothesis", "content": "Candidate H",
                  "evidence_refs": ["evidence-1"]}]
                if agent_id == "hypothesis_generation" else []
            ))
        orchestrator = ScientificResearchOrchestrator(provider)
        report = orchestrator.run({"question": "Study X"})
        self.assertTrue(report.memory["stored"])
        self.assertEqual(report.memory["epistemic_disposition"],
                         "UNVERIFIED_RESEARCH_OUTPUT")
        graph = orchestrator.memory_store.graph
        self.assertEqual(len(graph.query_nodes(kind="research_run")), 1)
        self.assertEqual(len(graph.query_nodes(kind="agent_output")), len(ROLE_ORDER))
        self.assertEqual(len(graph.query_nodes(kind="hypothesis")), 1)
        self.assertEqual(graph.query_nodes(kind="evidence_reference")[0]["payload"]["resolution"],
                         "UNRESOLVED")

    def test_store_path_reloads_and_persists_multiple_runs(self):
        calls = []
        def provider(*, agent_id, task, context):
            calls.append(agent_id)
            return valid_output(agent_id)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "research" / "memory.json"
            first = ScientificResearchOrchestrator(provider, store_path=path)
            report_one = first.run({"question": "Study A"})
            second = ScientificResearchOrchestrator(provider, store_path=path)
            report_two = second.run({"question": "Study B"})
            restored = PersistentResearchStore.load(path)
        self.assertNotEqual(report_one.memory["run_id"], report_two.memory["run_id"])
        self.assertEqual(len(restored.graph.query_nodes(kind="research_run")), 2)
        self.assertEqual(len(restored.graph.query_nodes(kind="agent_output")), 2 * len(ROLE_ORDER))

    def test_memory_ingestion_does_not_promote_claims(self):
        def provider(*, agent_id, task, context):
            return valid_output(agent_id)
        orchestrator = ScientificResearchOrchestrator(provider)
        report = orchestrator.run({"question": "Study X"})
        run_node = orchestrator.memory_store.graph.query_nodes(kind="research_run")[0]
        self.assertFalse(report.governance["transition_authorized"])
        self.assertEqual(run_node["payload"]["epistemic_disposition"],
                         "UNVERIFIED_RESEARCH_OUTPUT")
        self.assertEqual(report.memory["epistemic_disposition"],
                         "UNVERIFIED_RESEARCH_OUTPUT")


if __name__ == "__main__":
    unittest.main()
