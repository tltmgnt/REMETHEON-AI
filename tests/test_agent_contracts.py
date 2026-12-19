import unittest

from remetheon.research.agent_contracts import (
    ContractEnforcingProvider, ContractError, ContractLimits, validate_agent_output,
)


def valid(agent_id="research"):
    return {
        "schema_version": "remetheon.agent-output/1",
        "agent_id": agent_id,
        "status": "COMPLETED",
        "summary": "Candidate analysis completed.",
        "artifacts": [{
            "kind": "analysis",
            "content": "A bounded candidate description.",
            "evidence_refs": ["ev-001"],
        }],
        "limitations": ["No independent verification performed."],
        "requires_human_review": True,
    }


class AgentContractTests(unittest.TestCase):
    def test_valid_output_is_detached_and_accepted(self):
        source = valid()
        result = validate_agent_output(source, "research")
        self.assertEqual(result, source)
        self.assertIsNot(result, source)
        self.assertIsNot(result["artifacts"], source["artifacts"])

    def test_rejects_extra_or_missing_keys(self):
        source = valid()
        source["claim_is_true"] = True
        with self.assertRaises(ContractError):
            validate_agent_output(source, "research")

    def test_rejects_agent_spoofing(self):
        with self.assertRaises(ContractError):
            validate_agent_output(valid("other"), "research")

    def test_rejects_invalid_status_and_review_type(self):
        source = valid()
        source["status"] = "SUPPORTED"
        with self.assertRaises(ContractError):
            validate_agent_output(source, "research")
        source = valid()
        source["requires_human_review"] = "yes"
        with self.assertRaises(ContractError):
            validate_agent_output(source, "research")

    def test_enforces_output_bounds(self):
        with self.assertRaises(ContractError):
            validate_agent_output(valid(), "research",
                                  ContractLimits(max_summary_chars=5))

    def test_provider_wrapper_validates_response(self):
        provider = ContractEnforcingProvider(
            lambda **kwargs: valid(kwargs["agent_id"]))
        self.assertEqual(provider(agent_id="research", task={}, context={})["status"],
                         "COMPLETED")

    def test_provider_wrapper_rejects_misattributed_response(self):
        provider = ContractEnforcingProvider(lambda **kwargs: valid("spoofed"))
        with self.assertRaises(ContractError):
            provider(agent_id="research", task={}, context={})


if __name__ == "__main__":
    unittest.main()
