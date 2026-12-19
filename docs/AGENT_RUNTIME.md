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
