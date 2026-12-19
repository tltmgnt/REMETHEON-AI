import json
import unittest
from unittest.mock import patch

from remetheon.research.model_provider import (
    ModelProviderError, OpenAICompatibleConfig, OpenAICompatibleProvider,
    config_from_env,
)


def model_content(agent_id="research"):
    return {
        "schema_version": "remetheon.agent-output/1",
        "agent_id": agent_id,
        "status": "COMPLETED",
        "summary": "Candidate generated; not verified.",
        "artifacts": [{"kind": "candidate", "content": "A candidate.",
                       "evidence_refs": []}],
        "limitations": ["No independent verification."],
        "requires_human_review": True,
    }


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self.payload[:size]


class ModelProviderTests(unittest.TestCase):
    def config(self, **kwargs):
        values = dict(api_key="test-key", model="test-model",
                      base_url="https://example.invalid/v1",
                      max_retries=0)
        values.update(kwargs)
        return OpenAICompatibleConfig(**values)

    @patch("remetheon.research.model_provider.urlopen")
    def test_sends_request_and_returns_validated_output(self, mocked):
        envelope = {"choices": [{"message": {"content":
                    json.dumps(model_content())}}]}
        mocked.return_value = FakeResponse(json.dumps(envelope).encode())
        provider = OpenAICompatibleProvider(self.config())
        result = provider(agent_id="research", task={"question": "x"}, context={})
        self.assertEqual(result["agent_id"], "research")
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, "https://example.invalid/v1/chat/completions")
        self.assertIn("Bearer test-key", request.get_header("Authorization"))

    @patch("remetheon.research.model_provider.urlopen")
    def test_rejects_wrong_agent_identity(self, mocked):
        envelope = {"choices": [{"message": {"content":
                    json.dumps(model_content("spoofed"))}}]}
        mocked.return_value = FakeResponse(json.dumps(envelope).encode())
        provider = OpenAICompatibleProvider(self.config())
        with self.assertRaises(ValueError):
            provider(agent_id="research", task={}, context={})

    @patch("remetheon.research.model_provider.urlopen")
    def test_rejects_oversized_response(self, mocked):
        mocked.return_value = FakeResponse(b" " * 2048)
        provider = OpenAICompatibleProvider(self.config(max_response_bytes=1024))
        with self.assertRaises(ModelProviderError):
            provider(agent_id="research", task={}, context={})

    def test_requires_https_and_bounded_retry_values(self):
        with self.assertRaises(ValueError):
            self.config(base_url="http://example.invalid/v1")
        with self.assertRaises(ValueError):
            self.config(max_retries=9)

    @patch.dict("os.environ", {"REMETHEON_MODEL_API_KEY": "k",
                               "REMETHEON_MODEL_NAME": "m"}, clear=True)
    def test_reads_configuration_from_environment(self):
        config = config_from_env()
        self.assertEqual(config.model, "m")
        self.assertEqual(config.api_key, "k")


if __name__ == "__main__":
    unittest.main()
