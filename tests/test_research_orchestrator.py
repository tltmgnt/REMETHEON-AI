import unittest

from remetheon.research.agent_runtime import RuntimePolicy
from remetheon.research.research_orchestrator import (
    ROLE_ORDER, ScientificResearchOrchestrator,
)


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


if __name__ == "__main__":
    unittest.main()
