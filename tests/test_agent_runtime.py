import unittest

from remetheon.research.agent_runtime import (
    AgentSpec, BoundedAgentRuntime, RuntimePolicy,
)


class AgentRuntimeTests(unittest.TestCase):
    def test_runs_agents_in_order_and_chains_audit(self):
        calls = []
        def provider(*, agent_id, task, context):
            calls.append(agent_id)
            return {"accepted": True, "seen": sorted(context)}
        runtime = BoundedAgentRuntime(
            [AgentSpec("a", "research"), AgentSpec("b", "review")],
            provider, RuntimePolicy(max_steps=2))
        report = runtime.run({"question": "q"})
        self.assertEqual(calls, ["a", "b"])
        self.assertEqual(report.status, "COMPLETED")
        self.assertEqual(len(report.events), 2)
        self.assertEqual(report.events[1]["previous_digest"],
                         report.events[0]["digest"])
        self.assertFalse(report.transition_authorized)

    def test_capability_escalation_is_blocked(self):
        runtime = BoundedAgentRuntime(
            [AgentSpec("a", "executor", ("run_experiment",))],
            lambda **kwargs: {"ok": True},
            RuntimePolicy(allowed_capabilities=()))
        report = runtime.run({})
        self.assertEqual(report.status, "BLOCKED")
        self.assertEqual(report.results, [])

    def test_step_budget_stops_remaining_agents(self):
        calls = []
        runtime = BoundedAgentRuntime(
            [AgentSpec("a", "one"), AgentSpec("b", "two")],
            lambda **kwargs: calls.append(kwargs["agent_id"]) or {"ok": True},
            RuntimePolicy(max_steps=1))
        report = runtime.run({})
        self.assertEqual(calls, ["a"])
        self.assertEqual(report.status, "STEP_LIMIT_REACHED")

    def test_invalid_provider_output_fails_closed(self):
        runtime = BoundedAgentRuntime(
            [AgentSpec("a", "research")],
            lambda **kwargs: ["not", "a", "mapping"])
        report = runtime.run({})
        self.assertEqual(report.status, "FAILED")
        self.assertEqual(len(report.results), 0)

    def test_oversized_output_fails_closed(self):
        runtime = BoundedAgentRuntime(
            [AgentSpec("a", "research")],
            lambda **kwargs: {"text": "x" * 100},
            RuntimePolicy(max_output_chars=20))
        report = runtime.run({})
        self.assertEqual(report.status, "FAILED")


if __name__ == "__main__":
    unittest.main()
