# Bounded Agent Runtime

## Purpose

The provider-neutral runtime supplies a bounded execution shell for explicitly
registered research agents. It is an integration boundary, not an autonomous
scientific solver and not a model provider.

## Execution contract

- Agents are supplied as an ordered list of unique `AgentSpec` records.
- A host injects a provider callable. The runtime does not perform network calls
  or manage credentials.
- Each agent receives the original task and a read-only-by-copy context snapshot.
- Agent-declared capabilities must be included in the runtime policy allowlist.
- The number of agent steps and serialized output size are bounded.
- Provider exceptions, non-mapping output, invalid JSON values, and oversized
  output fail closed.
- Audit events contain payload digests and a previous-event digest, forming a
  tamper-evident sequence when the final digest is retained externally.

## Deliberate exclusions

The runtime does not provide process isolation, hard wall-clock timeouts,
concurrency, cancellation, persistent storage, authenticated identity, secure
secret handling, experiment execution, source-code execution, evidence-quality
assessment, or claim-state transitions. Capability labels are policy metadata,
not an operating-system sandbox. The host must enforce real permissions.

No runtime result authorizes a scientific claim or release. TECT-X remains a
separate governance gate; this runtime always reports
`transition_authorized=false`.

## Run focused tests

```sh
python -m unittest discover -s tests -p "test_agent_runtime.py" -v
```


## Structured model-output contract

```sh
python -m unittest discover -s tests -p "test_agent_contracts.py" -v
```

The optional `remetheon.research.agent_contracts.ContractEnforcingProvider`
wrapper validates an injected provider's response against
`remetheon.agent-output/1` before the runtime receives it. The contract
requires an exact top-level key set, a matching registered agent ID, a bounded
status/summary/artifact/limitations structure, and an explicit
`requires_human_review` boolean. Its statuses are COMPLETED, PARTIAL,
INCONCLUSIVE, and BLOCKED; scientific governance states such as SUPPORTED or
REPRODUCED are intentionally not model-output statuses.

Example integration:

```python
from remetheon.research.agent_contracts import ContractEnforcingProvider
from remetheon.research.agent_runtime import (
    AgentSpec, BoundedAgentRuntime, RuntimePolicy,
)

provider = ContractEnforcingProvider(your_model_provider)
runtime = BoundedAgentRuntime(
    agents=[AgentSpec("research", "Research analyst")],
    provider=provider,
    policy=RuntimePolicy(max_steps=1, max_output_chars=24000),
)
report = runtime.run({"question": "Analyze the supplied system"})
```

This validates response structure only. It does not verify factual correctness,
proof validity, evidence quality, semantic completeness, or truth. A valid
structured response is not a claim promotion or permission to run experiments.


## OpenAI-compatible model provider

`remetheon.research.model_provider.OpenAICompatibleProvider` is an optional
stdlib-only HTTP adapter. It uses an OpenAI-compatible chat-completions endpoint,
requests JSON output, parses the response, and passes it through the strict
agent-output contract before returning it to the runtime.

Configuration is read explicitly by the host:

```sh
export REMETHEON_MODEL_API_KEY="..."
export REMETHEON_MODEL_NAME="your-model-name"
# Optional for compatible gateways:
export REMETHEON_MODEL_BASE_URL="https://api.openai.com/v1"
```

Example:

```python
from remetheon.research.agent_runtime import AgentSpec, BoundedAgentRuntime, RuntimePolicy
from remetheon.research.model_provider import (
    OpenAICompatibleProvider, config_from_env,
)

provider = OpenAICompatibleProvider(config_from_env())
runtime = BoundedAgentRuntime(
    [AgentSpec("research", "Research analyst")],
    provider,
    RuntimePolicy(max_steps=1, max_output_chars=24000),
)
report = runtime.run({"question": "Analyze the provided system"})
```

The adapter has bounded request timeout, retry count, and response bytes. It
requires HTTPS and never persists credentials. It is not tied to a specific
model vendor; compatibility depends on the endpoint supporting the documented
chat-completions request shape and JSON-object response mode. No credentials or
live endpoint call are included in tests.

### Provider tests

```sh
python -m unittest discover -s tests -p "test_model_provider.py" -v
```

Network calls occur only when the host explicitly invokes the provider. Treat
all task/context material as potentially sensitive before sending it to an
external model service; deployment must configure data handling, retention,
regional, and access controls appropriate to the research.
